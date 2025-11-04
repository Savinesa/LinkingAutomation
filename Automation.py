# ifttt_ai_agent_stable.py
import os
import time
import json
import pickle
import pymongo
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from dotenv import load_dotenv
import google.generativeai as genai

# ---------- Setup ----------
load_dotenv()
IFTTT_EMAIL = os.getenv("IFTTT_EMAIL")
IFTTT_PASS = os.getenv("IFTTT_PASS")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MONGO_URI = os.getenv("MONGO_URI")

genai.configure(api_key=GEMINI_API_KEY)

# ---------- MongoDB ----------
client = pymongo.MongoClient(MONGO_URI)
db = client["Api"]
collection = db["SmartDeviceMongo"]

device = collection.find_one({"isDeleted": False}, sort=[("createdAt", pymongo.DESCENDING)])
if not device:
    raise Exception("No SmartDeviceMongo record found.")

service_name = device.get("brandName", "")
brand_email = device.get("brandEmail", "")
brand_pass = device.get("brandPassword", "")
device_name = device.get("deviceName", "")
action = device.get("action", "")

print(f"[Mongo] service={service_name}, email={brand_email}, pass={brand_pass[:6]}..., action={action}")
service_name = "SmartThings"  # temporary override


# ---------- Browser setup ----------
profile_path = os.path.abspath("chrome_profile")
os.makedirs(profile_path, exist_ok=True)
chrome_options = Options()
# chrome_options.add_argument("--headless=new")  # optional
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument(f"--user-data-dir={profile_path}")
chrome_options.add_argument("--profile-directory=Default")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

driver = webdriver.Chrome(options=chrome_options)
driver.implicitly_wait(5)
wait = WebDriverWait(driver, 20)

# ---------- Helpers ----------
def ask_gemini_selectors(task, html, use_ai=True):
    """Ask Gemini for selectors. Returns dict or {}. Non-fatal."""
    if not (use_ai and GEMINI_API_KEY):
        return {}
    prompt = f"""
You are a DOM automation assistant.
Task: {task}
Return JSON with keys: email_field, password_field, login_button, next_button.
Respond ONLY with JSON.
HTML:
{html[:50000]}
"""
    try:
        model = genai.GenerativeModel("models/gemini-2.5-flash")
        resp = model.generate_content(prompt)
        data = json.loads(resp.text)
        if isinstance(data, list):
            data = data[0]
        return data if isinstance(data, dict) else {}
    except Exception as e:
        print("Gemini JSON parse failed, raw:", getattr(e, "message", str(e)))
        return {}

def js_set_value(el, value):
    """Basic JS setter for input fields."""
    driver.execute_script(
        "arguments[0].focus(); arguments[0].value = arguments[1]; "
        "arguments[0].dispatchEvent(new Event('input', {bubbles:true})); "
        "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
        el, value
    )

def try_click(el):
    """Try normal click then JS click."""
    try:
        el.click()
        return True
    except Exception:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            driver.execute_script("arguments[0].click();", el)
            return True
        except Exception:
            return False

def enable_and_click(el):
    """If button is disabled, remove disabled attribute then click via JS."""
    try:
        driver.execute_script("arguments[0].removeAttribute('disabled');", el)
    except Exception:
        pass
    return try_click(el)

def scan_shadow_chain_select(driver, chain):
    """Navigate through shadow roots."""
    script = """
    let chain = arguments[0];
    function q(root, sel){ return root ? root.querySelector(sel) : null; }
    let cur = document;
    for (let i=0;i<chain.length;i++){
        let sel = chain[i];
        if (i===0){
            cur = q(document, sel);
        } else {
            if (!cur) return null;
            cur = cur.shadowRoot ? q(cur.shadowRoot, sel) : q(cur, sel);
        }
        if (!cur) return null;
    }
    return cur;
    """
    try:
        return driver.execute_script(script, chain)
    except Exception:
        return None

def find_input_in_frame_by_variants(variants):
    """Try several CSS selectors, return the first WebElement found or None."""
    for selector in variants:
        try:
            els = driver.find_elements(By.CSS_SELECTOR, selector)
            if els:
                return els[0]
        except Exception:
            continue
    return None

# ---------- Step 1: IFTTT login ----------
print("Opening IFTTT...")
driver.get("https://ifttt.com")
if os.path.exists("cookies.pkl"):
    try:
        cookies = pickle.load(open("cookies.pkl", "rb"))
        for c in cookies:
            if "expiry" in c:
                c.pop("expiry", None)
            driver.add_cookie(c)
        driver.refresh()
        time.sleep(2)
        print("Loaded cookies.")
    except Exception:
        pass

if "login" not in driver.current_url.lower():
    print("Already logged in, skipping login.")
else:
    print("Performing IFTTT login...")
    driver.get("https://ifttt.com/login")
    time.sleep(3)
    html = driver.page_source
    selectors = ask_gemini_selectors("Find selectors for IFTTT login form.", html)
    email_sel = selectors.get("email_field", "#user_username")
    pass_sel = selectors.get("password_field", "#user_password")
    btn_sel = selectors.get("login_button", "input[name='commit']")
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, email_sel))).send_keys(IFTTT_EMAIL)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, pass_sel))).send_keys(IFTTT_PASS)
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, btn_sel))).click()
        time.sleep(4)
        pickle.dump(driver.get_cookies(), open("cookies.pkl", "wb"))
        print("IFTTT login completed.")
    except Exception as e:
        print("IFTTT login error:", e)

# ---------- Step 2: Create applet ----------
print("Opening create page...")
driver.get("https://ifttt.com/create")
try:
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'If This')]"))).click()
    print("Clicked 'If This'.")
except Exception as e:
    print("Could not click If This:", e)
time.sleep(2)

# ---------- Step 3: Setup trigger ----------
print("Setting up IF condition...")
try:
    add_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Add')]")))
    add_btn.click()
    print("Clicked Add.")
except Exception:
    print("Add button not found; continuing.")

try:
    search_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder='Search services']")))
    search_box.clear()
    search_box.send_keys(service_name)
    time.sleep(1.5)
    service_el = wait.until(EC.element_to_be_clickable((By.XPATH, f"//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{service_name.lower()}')]")))
    service_el.click()
    print("Selected service:", service_name)
except Exception as e:
    print("Service selection failed:", e)

try:
    trigger_el = wait.until(EC.element_to_be_clickable((By.XPATH, f"//*[contains(text(),'Switched {action}')]")))
    trigger_el.click()
    print("Selected trigger:", action)
except Exception as e:
    print("Trigger selection failed:", e)

time.sleep(1)

# ---------- Step 4: Connect to provider ----------
print("Looking for Connect button...")
try:
    connect_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Connect') or contains(text(),'Authorize')]")))
    connect_btn.click()
    print("Clicked Connect.")
except Exception as e:
    print("Connect button not found:", e)

# ---------- Step 5: SmartThings popup (with stealth + cookie reuse) ----------
print("Handling provider popup...")
main_handle = driver.current_window_handle

try:
    # Wait for popup window
    WebDriverWait(driver, 25).until(lambda d: len(d.window_handles) > 1)
    popup = [h for h in driver.window_handles if h != main_handle][0]
    driver.switch_to.window(popup)
    print("Switched to popup window.")
    time.sleep(1.0)

    # ---- Stealth patch ----
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.chrome = {runtime: {}};
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
            Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
        """
    })

    # ---- Cookie reuse if available ----
    samsung_cookie_file = "samsung_cookies.pkl"
    if os.path.exists(samsung_cookie_file):
        print("Found Samsung cookies. Loading session...")
        cookies = pickle.load(open(samsung_cookie_file, "rb"))
        for c in cookies:
            if "expiry" in c:
                c.pop("expiry", None)
            driver.add_cookie(c)
        driver.refresh()
        time.sleep(3)
        print("Cookies loaded and refreshed.")
    else:
        print("No Samsung cookies found. Performing login...")

        # -------- Email field detection and stabilization --------
        def wait_for_stable_email_input(max_wait=30):
            for _ in range(max_wait):
                candidates = driver.find_elements(
                    By.CSS_SELECTOR,
                    "input[type='email'], input[name='account'], input#account, input[data-testid='test-input-signin-emailorphone']"
                )
                if not candidates:
                    time.sleep(0.5)
                    continue
                el = candidates[0]
                try:
                    base_html = driver.execute_script("return arguments[0].outerHTML;", el)
                    stable = True
                    for _ in range(6):
                        time.sleep(0.5)
                        cur_html = driver.execute_script("return arguments[0].outerHTML;", el)
                        if cur_html != base_html:
                            stable = False
                            break
                    if stable:
                        return el
                except Exception:
                    pass
            return None

        email_el = wait_for_stable_email_input()
        if not email_el:
            raise Exception("Email input not detected or not stable.")

        # -------- Human-like typing --------
        import random
        def react_safe_fill_with_typing(el, value):
            driver.execute_script("arguments[0].focus(); arguments[0].value = '';", el)
            for ch in value:
                el.send_keys(ch)
                time.sleep(random.uniform(0.09, 0.23))
            driver.execute_script("""
                const el = arguments[0];
                const tracker = el._valueTracker;
                if (tracker) tracker.setValue(el.value);
                el.dispatchEvent(new Event('input', {bubbles:true}));
                el.dispatchEvent(new Event('change', {bubbles:true}));
            """, el)

        react_safe_fill_with_typing(email_el, brand_email)
        print("Filled email manually with human-like typing.")

        # -------- Click Next --------
        next_clicked = False
        for _ in range(10):
            btns = driver.find_elements(By.CSS_SELECTOR, "button, input[type='submit']")
            for b in btns:
                txt = (b.text or "").strip().lower()
                if "next" in txt or "التالي" in txt:
                    driver.execute_script("arguments[0].removeAttribute('disabled');", b)
                    b.click()
                    next_clicked = True
                    print("Clicked Next/continue.")
                    break
            if next_clicked:
                break
            time.sleep(1)

        # -------- Wait for password --------
        pwd_el = None
        for _ in range(40):
            pwds = driver.find_elements(By.CSS_SELECTOR, "input[type='password'], input[name='password']")
            if pwds:
                pwd_el = pwds[0]
                break
            time.sleep(1)
        if not pwd_el:
            raise Exception("Password input not found.")

        driver.execute_script(
            "arguments[0].focus(); arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));",
            pwd_el, brand_pass
        )
        print("Filled password.")

        # -------- Click Login / Authorize --------
        login_clicked = False
        for _ in range(10):
            btns = driver.find_elements(By.XPATH, "//button[contains(.,'تسجيل') or contains(translate(.,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'sign')]")
            if btns:
                btns[0].click()
                login_clicked = True
                print("Clicked login button.")
                break
            time.sleep(1)

        if not login_clicked:
            try:
                f = driver.find_element(By.CSS_SELECTOR, "form")
                driver.execute_script("arguments[0].submit();", f)
                print("Submitted form as fallback.")
            except Exception:
                pass

        # After successful login, save cookies
        time.sleep(6)
        pickle.dump(driver.get_cookies(), open(samsung_cookie_file, "wb"))
        print("Samsung cookies saved for reuse.")

    # -------- Return to IFTTT --------
    WebDriverWait(driver, 60).until(lambda d: len(d.window_handles) == 1)
    driver.switch_to.window(main_handle)
    print("Provider popup finished and closed. Back to IFTTT.")

except Exception as e:
    print("Popup handling failed:", e)


driver.quit()
