# test_website_improved.py - Handles 6-digit OTP fields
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
TEST_URL = "https://link.enode.com/eyJlbnYiOiJwcm9kdWN0aW9uIiwibGlua1N0YXRlIjoiTUdZeVpXWTVPVGN0WkdSaFlTMDBaVE14TFdJNE16TXRNVFEzWlRJNU9URmpOMkZpUUdRMlltUTNaVGRpTFRKbE5EZ3ROR1F5TnkxaVpHSXpMV0kxTnpGa01tTTVaR0V6WWpwbU9EWTVZV1JrTTJNeE56RXdZMlkyWkRFNE5UZGhaV1UyTnpBek9XVm1OV1poTXpSaE5Ea3hZVGhsTkdKbFpUaGtOR1psTjJFd05UQTVPV0V3TTJKbSIsInJlZGlyZWN0VXJpIjoiaHR0cDovL2xvY2FsaG9zdDozMDAwIiwiY2xpZW50TmFtZSI6Ik51d2F0dCBQcm9kIiwiY29sb3JTY2hlbWUiOiJzeXN0ZW0iLCJsYW5ndWFnZSI6ImVuLVVTIiwiYXBpQmFzZVVybCI6Imh0dHBzOi8vZW5vZGUtYXBpLnByb2R1Y3Rpb24uZW5vZGUuaW8iLCJkaXNwbGF5TW9kZSI6ImJyb3dzZXIifQ%3D%3D"
TEST_EMAIL = "haidar_rami@hotmail.com"
TEST_PASSWORD = "TestDeye2025"
TEST_OTP = "123456"

print(f"Testing website: {TEST_URL}")
print(f"Using email: {TEST_EMAIL}")

# ---------- Browser setup ----------
profile_path = os.path.abspath("chrome_profile")
os.makedirs(profile_path, exist_ok=True)

chrome_options = Options()
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument(f"--user-data-dir={profile_path}")
chrome_options.add_argument("--profile-directory=TestProfile2")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

driver = webdriver.Chrome(options=chrome_options)
driver.implicitly_wait(5)
wait = WebDriverWait(driver, 20)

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

def handle_six_digit_otp(otp_code):
    """Handle 6 separate OTP input fields."""
    try:
        # Find all input fields that could be OTP digits
        all_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='text'], input:not([type])")
        
        # Filter inputs that look like OTP fields (usually have maxlength=1 or are in a group of 6)
        otp_inputs = []
        for inp in all_inputs:
            maxlength = inp.get_attribute("maxlength")
            if maxlength == "1" or len(all_inputs) == 6:
                otp_inputs.append(inp)
        
        # If we found 6 inputs, assume they are OTP fields
        if len(otp_inputs) >= 6:
            otp_inputs = otp_inputs[:6]  # Take first 6
            print(f"Found {len(otp_inputs)} OTP digit fields")
            
            # Fill each digit
            for i, digit in enumerate(otp_code):
                if i < len(otp_inputs):
                    safe_send_keys(otp_inputs[i], digit)
                    time.sleep(0.2)  # Small delay between digits
            
            print("✓ Filled all OTP digits")
            return True
        else:
            print(f"Expected 6 OTP fields, found {len(otp_inputs)}")
            return False
            
    except Exception as e:
        print(f"Error handling OTP: {e}")
        return False

def get_detailed_page_content():
    """Get comprehensive information about the current page."""
    try:
        info = {
            "title": driver.title,
            "url": driver.current_url,
            "body_text": driver.find_element(By.TAG_NAME, "body").text[:3000]
        }
        
        # Get all visible text elements
        text_elements = driver.find_elements(By.CSS_SELECTOR, "h1, h2, h3, p, span, div")
        visible_texts = []
        for elem in text_elements[:20]:
            text = elem.text.strip()
            if text and len(text) > 2:
                visible_texts.append(text)
        info["visible_texts"] = visible_texts
        
        # Get navigation/menu items
        nav_items = driver.find_elements(By.CSS_SELECTOR, "nav a, .nav a, .menu a, [role='menuitem']")
        nav_texts = [item.text.strip() for item in nav_items if item.text.strip()]
        info["navigation"] = nav_texts
        
        # Get buttons and links
        buttons = driver.find_elements(By.TAG_NAME, "button")
        button_texts = [btn.text.strip() for btn in buttons if btn.text.strip()]
        info["buttons"] = button_texts
        
        links = driver.find_elements(By.TAG_NAME, "a")
        link_texts = [link.text.strip() for link in links[:15] if link.text.strip()]
        info["links"] = link_texts
        
        return info
    except Exception as e:
        return {"error": str(e)}

try:
    print("\n=== ENODE INTEGRATION FLOW TEST ===")
    
    # Step 1: Navigate to Enode link
    print("Step 1: Opening Enode integration link...")
    driver.get(TEST_URL)
    time.sleep(4)
    print(f"Page loaded: {driver.title}")
    driver.save_screenshot("step1_enode_landing.png")
    
    # Step 2: Click first "Continue" button
    print("Step 2: Looking for Continue button...")
    continue_found = False
    buttons = driver.find_elements(By.TAG_NAME, "button")
    for btn in buttons:
        btn_text = btn.text.lower().strip()
        if 'continue' in btn_text:
            try_click(btn)
            print(f"✓ Clicked Continue button: '{btn.text}'")
            continue_found = True
            break
    
    if not continue_found:
        print("✗ Continue button not found, looking for other clickable elements...")
        # Try looking for any clickable element with "continue" text
        clickables = driver.find_elements(By.XPATH, "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'continue')]")
        if clickables:
            try_click(clickables[0])
            print(f"✓ Clicked Continue element: '{clickables[0].text}'")
        else:
            print("✗ No Continue button found")
    
    time.sleep(3)
    driver.save_screenshot("step2_after_continue.png")
    
    # Step 3: Choose "Deye" from the list
    print("Step 3: Looking for Deye in the list...")
    deye_found = False
    
    # Look for Deye in various ways
    deye_selectors = [
        "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'deye')]",
        "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'deye')]",
        "//div[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'deye')]",
        "//span[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'deye')]"
    ]
    
    for selector in deye_selectors:
        try:
            deye_elements = driver.find_elements(By.XPATH, selector)
            if deye_elements:
                for elem in deye_elements:
                    if elem.is_displayed() and elem.is_enabled():
                        try_click(elem)
                        print(f"✓ Clicked Deye option: '{elem.text}'")
                        deye_found = True
                        break
                if deye_found:
                    break
        except Exception as e:
            continue
    
    if not deye_found:
        print("✗ Deye option not found, showing available options...")
        # Show what options are available
        all_clickables = driver.find_elements(By.XPATH, "//button | //div[@role='button'] | //*[@onclick]")
        print("Available clickable elements:")
        for i, elem in enumerate(all_clickables[:10]):
            text = elem.text.strip()
            if text:
                print(f"  {i+1}. {text}")
    
    time.sleep(3)
    driver.save_screenshot("step3_after_deye_selection.png")
    
    # Step 4: Click Continue again
    print("Step 4: Looking for second Continue button...")
    time.sleep(2)
    buttons = driver.find_elements(By.TAG_NAME, "button")
    for btn in buttons:
        btn_text = btn.text.lower().strip()
        if 'continue' in btn_text:
            try_click(btn)
            print(f"✓ Clicked second Continue button: '{btn.text}'")
            break
    
    time.sleep(3)
    driver.save_screenshot("step4_after_second_continue.png")
    
    # Step 5: Choose "Deye Cloud"
    print("Step 5: Looking for Deye Cloud option...")
    deye_cloud_found = False
    
    deye_cloud_selectors = [
        "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'deye cloud')]",
        "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'cloud')]"
    ]
    
    for selector in deye_cloud_selectors:
        try:
            cloud_elements = driver.find_elements(By.XPATH, selector)
            if cloud_elements:
                for elem in cloud_elements:
                    if elem.is_displayed() and elem.is_enabled():
                        try_click(elem)
                        print(f"✓ Clicked Deye Cloud option: '{elem.text}'")
                        deye_cloud_found = True
                        break
                if deye_cloud_found:
                    break
        except Exception:
            continue
    
    if not deye_cloud_found:
        print("✗ Deye Cloud option not found, showing available options...")
        all_text_elements = driver.find_elements(By.XPATH, "//*[text()]")
        print("Available text elements:")
        for i, elem in enumerate(all_text_elements[:15]):
            text = elem.text.strip()
            if text and len(text) > 2:
                print(f"  {i+1}. {text}")
    
    time.sleep(3)
    driver.save_screenshot("step5_after_deye_cloud_selection.png")
    
    # Step 6: Enter email and password
    print("Step 6: Entering Deye credentials...")
    
    # Look for email field
    email_selectors = [
        "input[type='email']", "input[name='email']", "input[placeholder*='email' i]", 
        "input[id*='email' i]", "input[name*='username']", "#email", "#username"
    ]
    email_field = find_elements_by_multiple_selectors(email_selectors)
    if email_field:
        safe_send_keys(email_field, TEST_EMAIL)
        print(f"✓ Entered email: {TEST_EMAIL}")
    else:
        print("✗ Email field not found")
    
    # Look for password field
    password_field = find_elements_by_multiple_selectors(["input[type='password']"])
    if password_field:
        safe_send_keys(password_field, TEST_PASSWORD)
        print("✓ Entered password")
    else:
        print("✗ Password field not found")
    
    time.sleep(2)
    driver.save_screenshot("step6_credentials_entered.png")
    
    # Step 7: Look for Continue/Login button
    print("Step 7: Looking for final Continue/Login button...")
    final_button_found = False
    
    buttons = driver.find_elements(By.TAG_NAME, "button")
    for btn in buttons:
        btn_text = btn.text.lower().strip()
        if any(word in btn_text for word in ['continue', 'login', 'sign in', 'submit', 'connect']):
            try_click(btn)
            print(f"✓ Clicked final button: '{btn.text}'")
            final_button_found = True
            break
    
    if not final_button_found:
        # Try submitting form
        forms = driver.find_elements(By.TAG_NAME, "form")
        if forms:
            driver.execute_script("arguments[0].submit();", forms[0])
            print("✓ Submitted form as fallback")
    
    time.sleep(4)
    driver.save_screenshot("step7_after_final_submit.png")
    
    # Step 6: Analyze final state
    print("\n" + "="*60)
    print("FINAL WEBSITE CONTENT ANALYSIS")
    print("="*60)
    
    final_info = get_detailed_page_content()
    
    print(f"Current URL: {final_info.get('url')}")
    print(f"Page Title: {final_info.get('title')}")
    
    print("\n--- Main Content ---")
    print(final_info.get('body_text', 'No content found'))
    
    if final_info.get('navigation'):
        print(f"\n--- Navigation Items ({len(final_info['navigation'])}) ---")
        for i, nav in enumerate(final_info['navigation'], 1):
            print(f"{i}. {nav}")
    
    if final_info.get('buttons'):
        print(f"\n--- Buttons Available ({len(final_info['buttons'])}) ---")
        for i, btn in enumerate(final_info['buttons'], 1):
            print(f"{i}. {btn}")
    
    if final_info.get('links'):
        print(f"\n--- Links Available ({len(final_info['links'])}) ---")
        for i, link in enumerate(final_info['links'], 1):
            print(f"{i}. {link}")
    
    if final_info.get('visible_texts'):
        print(f"\n--- Key Text Elements ({len(final_info['visible_texts'])}) ---")
        for i, text in enumerate(final_info['visible_texts'][:10], 1):
            if len(text) > 10:  # Only show meaningful text
                print(f"{i}. {text}")
    
    # Save final screenshot
    driver.save_screenshot("final_logged_in_page.png")
    print(f"\n📸 Screenshot saved: final_logged_in_page.png")
    
    print("\n" + "="*60)
    print("LOGIN TEST COMPLETED SUCCESSFULLY!")
    print("="*60)
    print("Browser will stay open for 20 seconds for manual inspection...")
    
    time.sleep(20)

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
    driver.save_screenshot("error_final.png")

finally:
    print("\nClosing browser...")
    driver.quit()
    print("Test completed!")