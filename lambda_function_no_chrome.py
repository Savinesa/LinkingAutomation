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
        # Parse SQS message
        for record in event['Records']:
            message_body = json.loads(record['body'])
            
            # Extract automation parameters
            auth_url = message_body.get('AuthUrl')
            enode_email = message_body.get('EnodeEmail')
            enode_password = message_body.get('EnodePassword')
            brand = message_body.get('Brand', '').lower()
            subbrand = message_body.get('Subbrand', '').lower()
            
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
            
            # Upload result to S3
            result_key = f"results/{timestamp}/{request_id}.json"
            s3_client.put_object(
                Bucket=BUCKET_NAME,
                Key=result_key,
                Body=json.dumps(result, indent=2),
                ContentType='application/json'
            )
            
            print(f"Test result uploaded to S3: s3://{BUCKET_NAME}/{result_key}")
            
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
        
        # Upload error to S3
        error_result = {
            'success': False,
            'error': error_msg,
            'timestamp': timestamp,
            'request_id': request_id,
            'test_mode': True
        }
        
        error_key = f"errors/{timestamp}/{request_id}.json"
        s3_client.put_object(
            Bucket=BUCKET_NAME,
            Key=error_key,
            Body=json.dumps(error_result, indent=2),
            ContentType='application/json'
        )
        
        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': 'Test automation failed',
                'error': error_msg,
                'requestId': request_id,
                'errorLocation': f"s3://{BUCKET_NAME}/{error_key}"
            })
        }