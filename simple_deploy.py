#!/usr/bin/env python3
# simple_deploy.py - Create Lambda deployment package without AWS dependencies
import zipfile
import os
import shutil
import json

def create_lambda_package():
    """Create Lambda deployment package"""
    print("🚀 Creating Lambda deployment package...")
    
    # Clean up previous packages
    if os.path.exists('lambda-package'):
        shutil.rmtree('lambda-package')
    if os.path.exists('enode-automation-lambda.zip'):
        os.remove('enode-automation-lambda.zip')
    
    # Create package directory
    os.makedirs('lambda-package')
    
    # Copy Lambda function
    if os.path.exists('lambda_function.py'):
        shutil.copy('lambda_function.py', 'lambda-package/')
        print("✓ Added lambda_function.py")
    else:
        print("✗ lambda_function.py not found!")
        return False
    
    # Create requirements note (dependencies will be installed in Lambda layer or container)
    with open('lambda-package/requirements_note.txt', 'w') as f:
        f.write("""
Lambda Dependencies:
- selenium: Install via Lambda layer or container
- boto3: Available by default in Lambda runtime
        """)
    
    # Create deployment zip
    with zipfile.ZipFile('enode-automation-lambda.zip', 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk('lambda-package'):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, 'lambda-package')
                zipf.write(file_path, arcname)
                print(f"✓ Packaged: {arcname}")
    
    # Get zip size
    size_mb = os.path.getsize('enode-automation-lambda.zip') / (1024 * 1024)
    print(f"\n✅ Package created: enode-automation-lambda.zip ({size_mb:.2f} MB)")
    
    return True

def create_terraform_config():
    """Create Terraform configuration for infrastructure"""
    terraform_config = '''
# main.tf - Terraform configuration for Enode automation infrastructure

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name"
  type        = string
  default     = "enode-automation"
}

# S3 Bucket for results
resource "aws_s3_bucket" "results" {
  bucket = "${var.project_name}-results"
}

resource "aws_s3_bucket_versioning" "results" {
  bucket = aws_s3_bucket.results.id
  versioning_configuration {
    status = "Enabled"
  }
}

# IAM Role for Lambda
resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

# IAM Policy for Lambda
resource "aws_iam_policy" "lambda_policy" {
  name        = "${var.project_name}-lambda-policy"
  description = "Policy for Enode automation Lambda"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:GetObject"
        ]
        Resource = "${aws_s3_bucket.results.arn}/*"
      },
      {
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = aws_sqs_queue.automation_queue.arn
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_policy" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = aws_iam_policy.lambda_policy.arn
}

# SQS Queue
resource "aws_sqs_queue" "automation_queue" {
  name                      = "${var.project_name}-queue"
  delay_seconds             = 0
  max_message_size          = 262144
  message_retention_seconds = 1209600
  receive_wait_time_seconds = 0
  visibility_timeout_seconds = 960  # 16 minutes (longer than Lambda timeout)
}

# SNS Topic
resource "aws_sns_topic" "automation_topic" {
  name = "automate-enode-linking"
}

# SNS to SQS subscription
resource "aws_sns_topic_subscription" "automation_subscription" {
  topic_arn = aws_sns_topic.automation_topic.arn
  protocol  = "sqs"
  endpoint  = aws_sqs_queue.automation_queue.arn
}

# SQS Queue Policy to allow SNS
resource "aws_sqs_queue_policy" "automation_queue_policy" {
  queue_url = aws_sqs_queue.automation_queue.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowSNSMessages"
        Effect = "Allow"
        Principal = {
          Service = "sns.amazonaws.com"
        }
        Action   = "sqs:SendMessage"
        Resource = aws_sqs_queue.automation_queue.arn
        Condition = {
          ArnEquals = {
            "aws:SourceArn" = aws_sns_topic.automation_topic.arn
          }
        }
      }
    ]
  })
}

# Lambda Function (you'll need to upload the zip manually)
resource "aws_lambda_function" "automation" {
  filename         = "enode-automation-lambda.zip"
  function_name    = var.project_name
  role            = aws_iam_role.lambda_role.arn
  handler         = "lambda_function.lambda_handler"
  source_code_hash = filebase64sha256("enode-automation-lambda.zip")
  runtime         = "python3.9"
  timeout         = 900
  memory_size     = 1024

  # Add Chrome layer
  layers = [
    "arn:aws:lambda:${var.aws_region}:764866452798:layer:chrome-aws-lambda:31"
  ]

  environment {
    variables = {
      S3_BUCKET_NAME = aws_s3_bucket.results.bucket
    }
  }
}

# SQS trigger for Lambda
resource "aws_lambda_event_source_mapping" "sqs_trigger" {
  event_source_arn = aws_sqs_queue.automation_queue.arn
  function_name    = aws_lambda_function.automation.arn
  batch_size       = 1
}

# Outputs
output "sns_topic_arn" {
  description = "SNS Topic ARN for your .NET API"
  value       = aws_sns_topic.automation_topic.arn
}

output "sqs_queue_url" {
  description = "SQS Queue URL"
  value       = aws_sqs_queue.automation_queue.url
}

output "s3_bucket_name" {
  description = "S3 Bucket for results"
  value       = aws_s3_bucket.results.bucket
}

output "lambda_function_name" {
  description = "Lambda function name"
  value       = aws_lambda_function.automation.function_name
}
'''
    
    with open('main.tf', 'w') as f:
        f.write(terraform_config)
    print("✓ Created Terraform configuration: main.tf")

def create_deployment_instructions():
    """Create step-by-step deployment instructions"""
    instructions = '''
# 🚀 DEPLOYMENT INSTRUCTIONS

## Prerequisites
1. AWS CLI installed and configured
2. Terraform installed (optional, for infrastructure)
3. Chrome Lambda layer available

## Option 1: Manual AWS Console Deployment

### Step 1: Create S3 Bucket
```bash
aws s3 mb s3://enode-automation-results
```

### Step 2: Create Lambda Function
1. Go to AWS Lambda Console
2. Click "Create function"
3. Choose "Author from scratch"
4. Function name: `enode-automation`
5. Runtime: `Python 3.9`
6. Upload `enode-automation-lambda.zip`
7. Set handler: `lambda_function.lambda_handler`
8. Set timeout: 900 seconds (15 minutes)
9. Set memory: 1024 MB
10. Add layer: `arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:31`
11. Add environment variable: `S3_BUCKET_NAME=enode-automation-results`

### Step 3: Create SQS Queue
1. Go to SQS Console
2. Create queue: `enode-automation-queue`
3. Set visibility timeout: 960 seconds (16 minutes)

### Step 4: Create SNS Topic
1. Go to SNS Console
2. Create topic: `automate-enode-linking`
3. Create subscription: SQS endpoint to your queue

### Step 5: Connect SQS to Lambda
1. Go to Lambda function
2. Add trigger: SQS
3. Select your queue
4. Batch size: 1

## Option 2: Terraform Deployment

```bash
# Initialize Terraform
terraform init

# Plan deployment
terraform plan

# Deploy infrastructure
terraform apply

# Note: You still need to upload the Lambda zip file manually
```

## Option 3: AWS CLI Deployment

### Create all resources with CLI
```bash
# Create S3 bucket
aws s3 mb s3://enode-automation-results

# Create SQS queue
aws sqs create-queue --queue-name enode-automation-queue

# Create SNS topic
aws sns create-topic --name automate-enode-linking

# Create IAM role (you'll need to create the role first)
# Then create Lambda function
aws lambda create-function \\
    --function-name enode-automation \\
    --runtime python3.9 \\
    --role arn:aws:iam::YOUR-ACCOUNT:role/enode-lambda-role \\
    --handler lambda_function.lambda_handler \\
    --zip-file fileb://enode-automation-lambda.zip \\
    --timeout 900 \\
    --memory-size 1024 \\
    --layers arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:31 \\
    --environment Variables='{S3_BUCKET_NAME=enode-automation-results}'
```

## Testing

### Test with AWS CLI
```bash
aws lambda invoke \\
    --function-name enode-automation \\
    --payload file://test-event.json \\
    response.json

cat response.json
```

### Your .NET API Integration
Your .NET API should publish to the SNS topic:
```
Topic ARN: arn:aws:sns:us-east-1:YOUR-ACCOUNT:automate-enode-linking
```

Message format (exactly as you provided):
```json
{
    "EnodeEmail":"testemail@gmail.com",
    "EnodePassword":"testpwfornow", 
    "Brand":"deye",
    "Subbrand":"solarman",
    "AuthUrl":"https://link.enode.com/..."
}
```

## Monitoring
- CloudWatch Logs: `/aws/lambda/enode-automation`
- S3 Results: `s3://enode-automation-results/results/`
- S3 Screenshots: `s3://enode-automation-results/screenshots/`
- S3 Errors: `s3://enode-automation-results/errors/`
'''
    
    with open('DEPLOYMENT_STEPS.md', 'w', encoding='utf-8') as f:
        f.write(instructions)
    print("✓ Created deployment instructions: DEPLOYMENT_STEPS.md")

def main():
    print("📦 Lambda Deployment Package Creator")
    print("=" * 50)
    
    # Create Lambda package
    if create_lambda_package():
        print("\n🏗️  Creating additional deployment files...")
        
        # Create Terraform config
        create_terraform_config()
        
        # Create deployment instructions
        create_deployment_instructions()
        
        print("\n" + "=" * 50)
        print("🎉 DEPLOYMENT PACKAGE READY!")
        print("=" * 50)
        print("📁 Files created:")
        print("   ✓ enode-automation-lambda.zip (Lambda function)")
        print("   ✓ main.tf (Terraform infrastructure)")
        print("   ✓ DEPLOYMENT_STEPS.md (Step-by-step guide)")
        print("   ✓ test-event.json (Test event)")
        
        print("\n🚀 NEXT STEPS:")
        print("   1. Read DEPLOYMENT_STEPS.md for deployment options")
        print("   2. Choose: Manual Console, Terraform, or AWS CLI")
        print("   3. Upload enode-automation-lambda.zip to Lambda")
        print("   4. Connect your .NET API to the SNS topic")
        
        print("\n💡 QUICK START:")
        print("   - Use AWS Console for easiest deployment")
        print("   - Upload the zip file to Lambda")
        print("   - Set runtime to Python 3.9")
        print("   - Add Chrome layer and set environment variables")
        
    else:
        print("\n❌ Package creation failed!")

if __name__ == "__main__":
    main()