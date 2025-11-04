# test_website.py - Modified version to test your specific website
import os
import time
import json
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

# ---------- Test Configuration ----------
TEST_URL = "https://main.d2lqzxq0uzwhbq.amplifyapp.com"
TEST_EMAIL = "mohamad123@gmail.com"
TEST_PASSWORD = "Nuwatt@123"
TEST_OTP = "123456"

print(f"Testing website: {TEST_URL}")
print(f"Using email: {TEST_EMAIL}")

# ---------- Browser setup ----------
profile_path = os.path.abspath("chrome_profile")
os.makedirs(profile_path, exist_ok=True)

chrome_options = Options()
# Don't run headless so you can see what's happening
# chrome_options.add_argument("--headless=new")  
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument(f"--user-data-dir={profile_path}")
chrome_options.add_argument("--profile-directory=TestProfile")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

driver = webdriver.Chrome(options=chrome_options)
driver.implicitly_wait(5)
wait = WebDriverWait(driver, 20)

# ---------- Helper Functions ----------
def try_click(element):
    """Try normal click then JS click."""
    try:
        element.click()
        return True
    except Exception:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
            driver.execute_script("arguments[0].click();", element)
            return True
        except Exception:
            return False

def safe_send_keys(element, text):
    """Safely send keys to an element."""
    try:
        element.clear()
        element.send_keys(text)
        return True
    except Exception:
        try:
            driver.execute_script("arguments[0].focus(); arguments[0].value = '';", element)
            driver.execute_script("arguments[0].value = arguments[1];", element, text)
            driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles:true}));", element)
            return True
        except Exception:
            return False

def find_elements_by_multiple_selectors(selectors):
    """Try multiple selectors and return the first element found."""
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                return elements[0]
        except Exception:
            continue
    return None

def get_page_content():
    """Get information about what's on the current page."""
    try:
        # Get page title
        title = driver.title
        
        # Get current URL
        current_url = driver.current_url
        
        # Get main text content (first 2000 characters)
        body_text = driver.find_element(By.TAG_NAME, "body").text[:2000]
        
        # Get all links
        links = driver.find_elements(By.TAG_NAME, "a")
        link_texts = [link.text.strip() for link in links[:10] if link.text.strip()]
        
        # Get all buttons
        buttons = driver.find_elements(By.TAG_NAME, "button")
        button_texts = [btn.text.strip() for btn in buttons[:10] if btn.text.strip()]
        
        # Get form elements
        inputs = driver.find_elements(By.TAG_NAME, "input")
        input_info = []
        for inp in inputs[:10]:
            inp_type = inp.get_attribute("type") or "text"
            inp_placeholder = inp.get_attribute("placeholder") or ""
            inp_name = inp.get_attribute("name") or ""
            input_info.append(f"{inp_type} - {inp_name} - {inp_placeholder}")
        
        return {
            "title": title,
            "url": current_url,
            "body_text": body_text,
            "links": link_texts,
            "buttons": button_texts,
            "inputs": input_info
        }
    except Exception as e:
        return {"error": str(e)}

try:
    print("\n=== STEP 1: Opening the website ===")
    driver.get(TEST_URL)
    time.sleep(3)
    
    print(f"Page loaded. Current URL: {driver.current_url}")
    print(f"Page title: {driver.title}")
    
    # Take a screenshot of the initial page
    driver.save_screenshot("step1_initial_page.png")
    print("Screenshot saved: step1_initial_page.png")
    
    print("\n=== STEP 2: Looking for email field ===")
    
    # Common email field selectors
    email_selectors = [
        "input[type='email']",
        "input[name='email']",
        "input[placeholder*='email' i]",
        "input[placeholder*='Email' i]",
        "input[id*='email' i]",
        "input[name*='username']",
        "input[name*='user']",
        "#email",
        "#username",
        ".email input",
        ".username input"
    ]
    
    email_field = find_elements_by_multiple_selectors(email_selectors)
    
    if email_field:
        print("✓ Found email field!")
        safe_send_keys(email_field, TEST_EMAIL)
        print(f"✓ Entered email: {TEST_EMAIL}")
        time.sleep(1)
    else:
        print("✗ Could not find email field. Let me show you what's on the page:")
        page_info = get_page_content()
        print("Available inputs:", page_info.get("inputs", []))
        print("Available buttons:", page_info.get("buttons", []))
    
    print("\n=== STEP 3: Looking for password field ===")
    
    # Common password field selectors
    password_selectors = [
        "input[type='password']",
        "input[name='password']",
        "input[placeholder*='password' i]",
        "input[placeholder*='Password' i]",
        "input[id*='password' i]",
        "#password",
        ".password input"
    ]
    
    password_field = find_elements_by_multiple_selectors(password_selectors)
    
    if password_field:
        print("✓ Found password field!")
        safe_send_keys(password_field, TEST_PASSWORD)
        print("✓ Entered password")
        time.sleep(1)
    else:
        print("✗ Could not find password field")
    
    # Take screenshot after filling fields
    driver.save_screenshot("step2_filled_credentials.png")
    print("Screenshot saved: step2_filled_credentials.png")
    
    print("\n=== STEP 4: Looking for login/submit button ===")
    
    # Common login button selectors
    login_selectors = [
        "button[type='submit']",
        "input[type='submit']",
        "button:contains('Login')",
        "button:contains('Sign In')",
        "button:contains('Submit')",
        "[role='button']:contains('Login')",
        ".login-btn",
        ".submit-btn",
        "#login",
        "#submit"
    ]
    
    login_button = None
    
    # Try CSS selectors first
    for selector in login_selectors[:5]:  # Try the non-contains selectors first
        try:
            buttons = driver.find_elements(By.CSS_SELECTOR, selector)
            if buttons:
                login_button = buttons[0]
                break
        except Exception:
            continue
    
    # If not found, try finding by text content
    if not login_button:
        try:
            buttons = driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                btn_text = btn.text.lower().strip()
                if any(word in btn_text for word in ['login', 'sign in', 'submit', 'enter']):
                    login_button = btn
                    break
        except Exception:
            pass
    
    if login_button:
        print(f"✓ Found login button: '{login_button.text}'")
        try_click(login_button)
        print("✓ Clicked login button")
        time.sleep(3)
    else:
        print("✗ Could not find login button. Trying to submit form...")
        try:
            # Try to submit any form on the page
            forms = driver.find_elements(By.TAG_NAME, "form")
            if forms:
                driver.execute_script("arguments[0].submit();", forms[0])
                print("✓ Submitted form")
                time.sleep(3)
        except Exception as e:
            print(f"✗ Could not submit form: {e}")
    
    # Take screenshot after login attempt
    driver.save_screenshot("step3_after_login_attempt.png")
    print("Screenshot saved: step3_after_login_attempt.png")
    
    print("\n=== STEP 5: Looking for OTP field ===")
    time.sleep(2)  # Wait a bit for page to load
    
    # Common OTP field selectors
    otp_selectors = [
        "input[name*='otp' i]",
        "input[name*='code' i]",
        "input[placeholder*='otp' i]",
        "input[placeholder*='code' i]",
        "input[placeholder*='verification' i]",
        "input[id*='otp' i]",
        "input[id*='code' i]",
        "input[type='number']",
        ".otp input",
        ".code input",
        ".verification input"
    ]
    
    otp_field = find_elements_by_multiple_selectors(otp_selectors)
    
    if otp_field:
        print("✓ Found OTP field!")
        safe_send_keys(otp_field, TEST_OTP)
        print(f"✓ Entered OTP: {TEST_OTP}")
        time.sleep(1)
        
        # Look for OTP submit button
        otp_submit_selectors = [
            "button[type='submit']",
            "input[type='submit']",
            "button:contains('Verify')",
            "button:contains('Submit')",
            "button:contains('Confirm')"
        ]
        
        otp_submit = find_elements_by_multiple_selectors(otp_submit_selectors)
        if otp_submit:
            print("✓ Found OTP submit button!")
            try_click(otp_submit)
            print("✓ Clicked OTP submit")
            time.sleep(3)
        else:
            print("Trying to submit OTP by pressing Enter...")
            otp_field.send_keys(Keys.RETURN)
            time.sleep(3)
    else:
        print("✗ Could not find OTP field (maybe not required or different flow)")
    
    # Take screenshot after OTP
    driver.save_screenshot("step4_after_otp.png")
    print("Screenshot saved: step4_after_otp.png")
    
    print("\n=== STEP 6: Analyzing final page content ===")
    time.sleep(2)
    
    final_page_info = get_page_content()
    
    print("\n" + "="*60)
    print("FINAL PAGE ANALYSIS")
    print("="*60)
    print(f"Current URL: {final_page_info.get('url', 'Unknown')}")
    print(f"Page Title: {final_page_info.get('title', 'Unknown')}")
    print("\n--- Page Content (first 2000 characters) ---")
    print(final_page_info.get('body_text', 'No text content found'))
    
    if final_page_info.get('links'):
        print(f"\n--- Links found ({len(final_page_info['links'])}) ---")
        for i, link in enumerate(final_page_info['links'][:10], 1):
            print(f"{i}. {link}")
    
    if final_page_info.get('buttons'):
        print(f"\n--- Buttons found ({len(final_page_info['buttons'])}) ---")
        for i, btn in enumerate(final_page_info['buttons'][:10], 1):
            print(f"{i}. {btn}")
    
    if final_page_info.get('inputs'):
        print(f"\n--- Input fields found ({len(final_page_info['inputs'])}) ---")
        for i, inp in enumerate(final_page_info['inputs'][:10], 1):
            print(f"{i}. {inp}")
    
    # Take final screenshot
    driver.save_screenshot("step5_final_page.png")
    print("\nScreenshot saved: step5_final_page.png")
    
    print("\n" + "="*60)
    print("TEST COMPLETED!")
    print("="*60)
    print("Check the screenshots to see what happened at each step.")
    print("The browser will stay open for 30 seconds so you can inspect manually.")
    
    # Keep browser open for inspection
    time.sleep(30)

except Exception as e:
    print(f"\n❌ ERROR occurred: {e}")
    import traceback
    traceback.print_exc()
    
    # Save error screenshot
    try:
        driver.save_screenshot("error_screenshot.png")
        print("Error screenshot saved: error_screenshot.png")
    except:
        pass

finally:
    print("\nClosing browser...")
    driver.quit()
    print("Test completed!")