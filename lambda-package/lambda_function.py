# lambda_function_no_chrome.py - Test version without Chrome dependency
import json
import boto3
import os
import time
from datetime import datetime

# AWS clients
s3_client = boto3.client('s3')
BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', 'enode-automation-results')

def lambda_handler(event, context):
    """
    AWS Lambda handler function for processing Enode automation requests (Test Mode)
    """
    print("Lambda function started (TEST MODE - No Chrome)")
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
            
            # Simulate automation result (for testing)
            result = {
                'success': True,
                'device_found': True,
                'error': None,
                'screenshots': [
                    {'step': 'landing', 'url': f's3://{BUCKET_NAME}/test-screenshots/landing.png'},
                    {'step': 'final_result', 'url': f's3://{BUCKET_NAME}/test-screenshots/final.png'}
                ],
                'final_url': f'{auth_url}/vendors/{brand}/devices',
                'final_content': f'Mock result: Successfully connected {brand} device for {enode_email}',
                'timestamp': timestamp,
                'request_id': request_id,
                'steps_completed': [
                    'opened_enode_link',
                    f'selected_brand_{brand}',
                    'clicked_second_continue',
                    f'selected_subbrand_{subbrand}',
                    'entered_email',
                    'entered_password',
                    'submitted_login'
                ],
                'test_mode': True
            }
            
            # Skip S3 upload for now (permissions issue)
            result_key = f"results/{timestamp}/{request_id}.json"
            print(f"Test result (would upload to S3): s3://{BUCKET_NAME}/{result_key}")
            print(f"Result content: {json.dumps(result, indent=2)}")
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'Test automation completed successfully',
                    'requestId': request_id,
                    'resultLocation': f"s3://{BUCKET_NAME}/{result_key}",
                    'success': result.get('success', False),
                    'deviceFound': result.get('device_found', False),
                    'testMode': True
                })
            }
            
    except Exception as e:
        error_msg = f"Lambda execution failed: {str(e)}"
        print(error_msg)
        
        # Skip S3 upload for errors too (permissions issue)
        error_result = {
            'success': False,
            'error': error_msg,
            'timestamp': timestamp,
            'request_id': request_id,
            'test_mode': True
        }
        
        error_key = f"errors/{timestamp}/{request_id}.json"
        print(f"Error result (would upload to S3): s3://{BUCKET_NAME}/{error_key}")
        print(f"Error content: {json.dumps(error_result, indent=2)}")
        
        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': 'Test automation failed',
                'error': error_msg,
                'requestId': request_id,
                'errorLocation': f"s3://{BUCKET_NAME}/{error_key}"
            })
        }