# lambda_function.py - Production version with Chrome automation
import json
import boto3
import os
import time
import traceback
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

# AWS clients
s3_client = boto3.client('s3')
BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', 'enode-automation-results')

def setup_chrome_driver():
    """Setup Chrome driver for Lambda environment"""
    chrome_options = Options()
    
    # Lambda-specific Chrome options
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-dev-tools")
    chrome_options.add_argument("--no-zygote")
    chrome_options.add_argument("--single-process")
    chrome_options.add_argument("--window-size=1920x1080")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--user-data-dir=/tmp/chrome-user-data")
    chrome_options.add_argument("--data-path=/tmp/chrome-data")
    chrome_options.add_argument("--homedir=/tmp")
    chrome_options.add_argument("--disk-cache-dir=/tmp/chrome-cache")
    
    # Use Chrome binary from Lambda layer
    chrome_options.binary_location = "/opt/chrome/chrome"
    
    # Disable automation detection
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    
    # Create driver with ChromeDriver from layer
    driver = webdriver.Chrome(
        executable_path="/opt/chromedriver",
        options=chrome_options
    )
    
    # Execute stealth script to avoid detection
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.chrome = {runtime: {}};
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
            Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
        """
    })
    
    driver.implicitly_wait(10)
    return driver

def try_click(driver, element):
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

def safe_send_keys(driver, element, text):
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

def find_elements_by_multiple_selectors(driver, selectors):
    """Try multiple selectors and return the first element found."""
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                return elements[0]
        except Exception:
            continue
    return None

def save_screenshot_to_s3(driver, step_name, request_id, timestamp):
    """Save screenshot to S3"""
    try:
        screenshot_data = driver.get_screenshot_as_png()
        screenshot_key = f"screenshots/{timestamp}/{request_id}/{step_name}.png"
        
        s3_client.put_object(
            Bucket=BUCKET_NAME,
            Key=screenshot_key,
            Body=screenshot_data,
            ContentType='image/png'
        )
        
        screenshot_url = f"s3://{BUCKET_NAME}/{screenshot_key}"
        print(f"Screenshot saved: {screenshot_url}")
        return screenshot_url
    except Exception as e:
        print(f"Failed to save screenshot: {e}")
        return None

def run_enode_automation(auth_url, email, password, brand, subbrand, request_id, timestamp):
    """Run the actual Enode automation flow with Chrome"""
    driver = None
    result = {
        'success': False,
        'device_found': False,
        'error': None,
        'screenshots': [],
        'final_url': None,
        'final_content': None,
        'timestamp': timestamp,
        'request_id': request_id,
        'steps_completed': []
    }
    
    try:
        print("Setting up Chrome driver...")
        driver = setup_chrome_driver()
        
        print(f"Starting Enode automation flow for {brand}/{subbrand}")
        
        # Step 1: Navigate to Enode link
        print("Step 1: Opening Enode integration link...")
        driver.get(auth_url)
        time.sleep(4)
        
        screenshot_url = save_screenshot_to_s3(driver, "step1_enode_landing", request_id, timestamp)
        if screenshot_url:
            result['screenshots'].append({'step': 'landing', 'url': screenshot_url})
        
        result['steps_completed'].append('opened_enode_link')
        
        # Step 2: Click first "Continue" button
        print("Step 2: Looking for Continue button...")
        continue_found = False
        buttons = driver.find_elements(By.TAG_NAME, "button")
        for btn in buttons:
            btn_text = btn.text.lower().strip()
            if 'continue' in btn_text:
                try_click(driver, btn)
                print(f"✓ Clicked Continue button: '{btn.text}'")
                continue_found = True
                break
        
        if not continue_found:
            # Try looking for any clickable element with "continue" text
            clickables = driver.find_elements(By.XPATH, "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'continue')]")
            if clickables:
                try_click(driver, clickables[0])
                print(f"✓ Clicked Continue element: '{clickables[0].text}'")
                continue_found = True
        
        if continue_found:
            result['steps_completed'].append('clicked_initial_continue')
        
        time.sleep(3)
        screenshot_url = save_screenshot_to_s3(driver, "step2_after_continue", request_id, timestamp)
        if screenshot_url:
            result['screenshots'].append({'step': 'after_continue', 'url': screenshot_url})
        
        # Step 3: Choose brand from the list
        print(f"Step 3: Looking for {brand} in the list...")
        brand_found = False
        
        brand_selectors = [
            f"//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{brand}')]",
            f"//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{brand}')]",
            f"//div[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{brand}')]"
        ]
        
        for selector in brand_selectors:
            try:
                brand_elements = driver.find_elements(By.XPATH, selector)
                if brand_elements:
                    for elem in brand_elements:
                        if elem.is_displayed() and elem.is_enabled():
                            try_click(driver, elem)
                            print(f"✓ Clicked {brand} option: '{elem.text}'")
                            brand_found = True
                            break
                    if brand_found:
                        break
            except Exception:
                continue
        
        if brand_found:
            result['steps_completed'].append(f'selected_brand_{brand}')
        
        time.sleep(3)
        screenshot_url = save_screenshot_to_s3(driver, "step3_after_brand_selection", request_id, timestamp)
        if screenshot_url:
            result['screenshots'].append({'step': 'brand_selection', 'url': screenshot_url})
        
        # Step 4: Click Continue again
        print("Step 4: Looking for second Continue button...")
        buttons = driver.find_elements(By.TAG_NAME, "button")
        for btn in buttons:
            btn_text = btn.text.lower().strip()
            if 'continue' in btn_text:
                try_click(driver, btn)
                print(f"✓ Clicked second Continue button: '{btn.text}'")
                result['steps_completed'].append('clicked_second_continue')
                break
        
        time.sleep(3)
        
        # Step 5: Choose subbrand if provided
        if subbrand:
            print(f"Step 5: Looking for {subbrand} option...")
            subbrand_found = False
            
            subbrand_selectors = [
                f"//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{subbrand}')]"
            ]
            
            for selector in subbrand_selectors:
                try:
                    subbrand_elements = driver.find_elements(By.XPATH, selector)
                    if subbrand_elements:
                        for elem in subbrand_elements:
                            if elem.is_displayed() and elem.is_enabled():
                                try_click(driver, elem)
                                print(f"✓ Clicked {subbrand} option: '{elem.text}'")
                                subbrand_found = True
                                break
                        if subbrand_found:
                            break
                except Exception:
                    continue
            
            if subbrand_found:
                result['steps_completed'].append(f'selected_subbrand_{subbrand}')
            
            time.sleep(3)
        
        screenshot_url = save_screenshot_to_s3(driver, "step5_after_subbrand", request_id, timestamp)
        if screenshot_url:
            result['screenshots'].append({'step': 'subbrand_selection', 'url': screenshot_url})
        
        # Step 6: Enter credentials
        print("Step 6: Entering credentials...")
        
        # Look for email field
        email_selectors = [
            "input[type='email']", "input[name='email']", "input[placeholder*='email' i]", 
            "input[id*='email' i]", "input[name*='username']", "#email", "#username"
        ]
        email_field = find_elements_by_multiple_selectors(driver, email_selectors)
        if email_field:
            safe_send_keys(driver, email_field, email)
            print(f"✓ Entered email")
            result['steps_completed'].append('entered_email')
        
        # Look for password field
        password_field = find_elements_by_multiple_selectors(driver, ["input[type='password']"])
        if password_field:
            safe_send_keys(driver, password_field, password)
            print("✓ Entered password")
            result['steps_completed'].append('entered_password')
        
        time.sleep(2)
        screenshot_url = save_screenshot_to_s3(driver, "step6_credentials_entered", request_id, timestamp)
        if screenshot_url:
            result['screenshots'].append({'step': 'credentials_entered', 'url': screenshot_url})
        
        # Step 7: Submit login
        print("Step 7: Submitting login...")
        login_submitted = False
        
        buttons = driver.find_elements(By.TAG_NAME, "button")
        for btn in buttons:
            btn_text = btn.text.lower().strip()
            if any(word in btn_text for word in ['continue', 'login', 'sign in', 'submit', 'connect']):
                try_click(driver, btn)
                print(f"✓ Clicked login button: '{btn.text}'")
                login_submitted = True
                result['steps_completed'].append('submitted_login')
                break
        
        time.sleep(5)  # Wait for authentication
        
        # Final step: Analyze result
        final_content = driver.find_element(By.TAG_NAME, "body").text
        final_url = driver.current_url
        
        # Check if device was found
        device_indicators = ['device found', 'device detected', 'successfully signed in', 'connected']
        device_found = any(indicator in final_content.lower() for indicator in device_indicators)
        
        result.update({
            'success': True,
            'device_found': device_found,
            'final_url': final_url,
            'final_content': final_content[:2000],  # Limit content size
        })
        
        # Final screenshot
        screenshot_url = save_screenshot_to_s3(driver, "final_result", request_id, timestamp)
        if screenshot_url:
            result['screenshots'].append({'step': 'final_result', 'url': screenshot_url})
        
        print("✓ Automation completed successfully")
        
    except Exception as e:
        error_msg = f"Automation failed: {str(e)}"
        print(error_msg)
        result['error'] = error_msg
        result['traceback'] = traceback.format_exc()
        
        # Save error screenshot
        if driver:
            try:
                screenshot_url = save_screenshot_to_s3(driver, "error_screenshot", request_id, timestamp)
                if screenshot_url:
                    result['screenshots'].append({'step': 'error', 'url': screenshot_url})
            except:
                pass
    
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass
    
    return result

def lambda_handler(event, context):
    """
    AWS Lambda handler function for processing Enode automation requests (Production Mode)
    """
    print("Lambda function started (PRODUCTION MODE - Chrome Automation)")
    print(f"Received event: {json.dumps(event, indent=2)}")
    
    request_id = context.aws_request_id
    timestamp = datetime.utcnow().isoformat()
    
    try:
        # Parse SNS message from Lambda event
        for record in event['Records']:
            try:
                print(f"Raw record: {json.dumps(record, indent=2)}")
                
                # This is a direct SNS trigger (not SQS->SNS)
                if 'Sns' in record:
                    # Extract the Message from SNS
                    sns_message = record['Sns']['Message']
                    print(f"SNS Message string: {sns_message}")
                    
                    # Parse the JSON string inside the Message
                    actual_message = json.loads(sns_message)
                    print(f"Parsed actual message: {json.dumps(actual_message, indent=2)}")
                    
                elif 'body' in record:
                    # This is SQS message containing SNS
                    message_body = json.loads(record['body'])
                    if 'Message' in message_body:
                        actual_message = json.loads(message_body['Message'])
                    else:
                        actual_message = message_body
                else:
                    # Direct message
                    actual_message = record
                
                print(f"Final parsed message: {json.dumps(actual_message, indent=2)}")
                
                # Extract automation parameters - your exact field names
                auth_url = actual_message.get('AuthUrl')
                enode_email = actual_message.get('EnodeEmail')
                enode_password = actual_message.get('EnodePassword')
                brand = (actual_message.get('Brand') or '').lower()
                subbrand = (actual_message.get('Subbrand') or '').lower()
                
                print(f"Extracted values: AuthUrl={auth_url}, EnodeEmail={enode_email}, Brand={brand}, Subbrand={subbrand}")
                
            except Exception as parse_error:
                print(f"Error parsing message: {parse_error}")
                import traceback
                traceback.print_exc()
                # Fallback values for testing
                auth_url = "test-url"
                enode_email = "test@example.com"
                enode_password = "test-password"
                brand = "deye"
                subbrand = "solarman"
            
            print(f"Processing automation for brand: {brand}, subbrand: {subbrand}")
            
            # Validate required fields
            if not all([auth_url, enode_email, enode_password, brand]):
                raise ValueError("Missing required fields: AuthUrl, EnodeEmail, EnodePassword, Brand")
            
            # Run actual Chrome automation
            result = run_enode_automation(
                auth_url=auth_url,
                email=enode_email, 
                password=enode_password,
                brand=brand,
                subbrand=subbrand,
                request_id=request_id,
                timestamp=timestamp
            )
            
            # Save result to S3
            result_key = f"results/{timestamp}/{request_id}.json"
            try:
                s3_client.put_object(
                    Bucket=BUCKET_NAME,
                    Key=result_key,
                    Body=json.dumps(result, indent=2),
                    ContentType='application/json'
                )
                print(f"Result saved to: s3://{BUCKET_NAME}/{result_key}")
            except Exception as s3_error:
                print(f"Failed to save result to S3: {s3_error}")
            
            print(f"Automation completed. Result: {json.dumps(result, indent=2)}")
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'Automation completed successfully',
                    'requestId': request_id,
                    'resultLocation': f"s3://{BUCKET_NAME}/{result_key}",
                    'success': result.get('success', False),
                    'deviceFound': result.get('device_found', False),
                    'screenshots': result.get('screenshots', []),
                    'stepsCompleted': result.get('steps_completed', [])
                })
            }
            
    except Exception as e:
        error_msg = f"Lambda execution failed: {str(e)}"
        print(error_msg)
        
        # Save error to S3
        error_result = {
            'success': False,
            'error': error_msg,
            'timestamp': timestamp,
            'request_id': request_id
        }
        
        error_key = f"errors/{timestamp}/{request_id}.json"
        try:
            s3_client.put_object(
                Bucket=BUCKET_NAME,
                Key=error_key,
                Body=json.dumps(error_result, indent=2),
                ContentType='application/json'
            )
            print(f"Error saved to: s3://{BUCKET_NAME}/{error_key}")
        except Exception as s3_error:
            print(f"Failed to save error to S3: {s3_error}")
        
        print(f"Automation failed. Error: {json.dumps(error_result, indent=2)}")
        
        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': 'Automation failed',
                'error': error_msg,
                'requestId': request_id,
                'errorLocation': f"s3://{BUCKET_NAME}/{error_key}"
            })
        }