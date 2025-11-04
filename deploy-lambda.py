# deploy-lambda.py - Simple deployment helper
import boto3
import zipfile
import os
import json
import time

def create_deployment_package():
    """Create Lambda deployment package"""
    print("Creating deployment package...")
    
    # Create temporary directory for package
    if not os.path.exists('lambda-package'):
        os.makedirs('lambda-package')
    
    # Files to include in package
    files_to_package = [
        'lambda_function.py'
    ]
    
    # Copy files
    for file in files_to_package:
        if os.path.exists(file):
            os.system(f'copy {file} lambda-package\\')
            print(f"Added {file}")
    
    # Create zip file
    with zipfile.ZipFile('enode-automation-lambda.zip', 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk('lambda-package'):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, 'lambda-package')
                zipf.write(file_path, arcname)
                print(f"Packaged: {arcname}")
    
    print("✓ Deployment package created: enode-automation-lambda.zip")
    return 'enode-automation-lambda.zip'

def deploy_to_aws(zip_file, function_name='enode-automation'):
    """Deploy Lambda function to AWS"""
    print(f"Deploying {function_name} to AWS...")
    
    lambda_client = boto3.client('lambda')
    
    try:
        # Read zip file
        with open(zip_file, 'rb') as f:
            zip_content = f.read()
        
        # Try to update existing function first
        try:
            response = lambda_client.update_function_code(
                FunctionName=function_name,
                ZipFile=zip_content
            )
            print(f"✓ Updated existing function: {function_name}")
            return response
            
        except lambda_client.exceptions.ResourceNotFoundException:
            print(f"Function {function_name} not found, creating new function...")
            
            # Create new function
            response = lambda_client.create_function(
                FunctionName=function_name,
                Runtime='python3.9',
                Role='arn:aws:iam::YOUR-ACCOUNT-ID:role/lambda-execution-role',  # Update this
                Handler='lambda_function.lambda_handler',
                Code={'ZipFile': zip_content},
                Timeout=900,  # 15 minutes
                MemorySize=1024,  # 1 GB
                Environment={
                    'Variables': {
                        'S3_BUCKET_NAME': 'enode-automation-results'
                    }
                },
                # Add Chrome layer ARN
                Layers=[
                    'arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:31'
                ]
            )
            print(f"✓ Created new function: {function_name}")
            return response
            
    except Exception as e:
        print(f"✗ Deployment failed: {e}")
        return None

def create_test_event():
    """Create test event file"""
    test_event = {
        "Records": [
            {
                "body": json.dumps({
                    "AuthUrl": "https://link.enode.com/eyJlbnYiOiJwcm9kdWN0aW9uIiwibGlua1N0YXRlIjoiTUdZeVpXWTVPVGN0WkdSaFlTMDBaVE14TFdJNE16TXRNVFEzWlRJNU9URmpOMkZpUUdRMlltUTNaVGRpTFRKbE5EZ3ROR1F5TnkxaVpHSXpMV0kxTnpGa01tTTVaR0V6WWpvNU9XWm1PV0kwWmpSaU1qQmpNMkV3WVRVNU5qTm1NemsyT0RjMk1qQTRPRFJtWWpSallqZG1OMk14TVdKaU5Ua3hNamhrT1RKa05qWTVaV0UxWXpWbCIsInJlZGlyZWN0VXJpIjoiaHR0cHM6Ly9udXdhdHQuaW8iLCJjbGllbnROYW1lIjoiTnV3YXR0IFByb2QiLCJjb2xvclNjaGVtZSI6InN5c3RlbSIsImxhbmd1YWdlIjoiZW4tVVMiLCJhcGlCYXNlVXJsIjoiaHR0cHM6Ly9lbm9kZS1hcGkucHJvZHVjdGlvbi5lbm9kZS5pbyIsImRpc3BsYXlNb2RlIjoiYnJvd3NlciJ9",
                    "EnodeEmail": "testemail@gmail.com",
                    "EnodePassword": "testpwfornow",
                    "Brand": "deye",
                    "Subbrand": "solarman"
                })
            }
        ]
    }
    
    with open('test-event.json', 'w') as f:
        json.dump(test_event, f, indent=2)
    
    print("✓ Test event created: test-event.json")

def main():
    """Main deployment process"""
    print("🚀 Starting Lambda deployment process...")
    
    # Step 1: Create deployment package
    zip_file = create_deployment_package()
    
    # Step 2: Create test event
    create_test_event()
    
    # Step 3: Display next steps
    print("\n" + "="*60)
    print("DEPLOYMENT PACKAGE READY!")
    print("="*60)
    print(f"📦 Package: {zip_file}")
    print("📋 Test event: test-event.json")
    
    print("\n🔧 NEXT STEPS:")
    print("1. Update IAM role ARN in deploy_to_aws() function")
    print("2. Create S3 bucket: aws s3 mb s3://enode-automation-results")
    print("3. Run: python deploy-lambda.py --deploy")
    print("4. Add SQS trigger via AWS Console or CLI")
    
    print("\n💡 MANUAL DEPLOYMENT:")
    print("- Upload enode-automation-lambda.zip to AWS Lambda Console")
    print("- Set runtime: Python 3.9")
    print("- Set handler: lambda_function.lambda_handler") 
    print("- Set timeout: 900 seconds")
    print("- Set memory: 1024 MB")
    print("- Add Chrome layer ARN")
    print("- Set S3_BUCKET_NAME environment variable")

if __name__ == "__main__":
    main()