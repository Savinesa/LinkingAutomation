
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
aws lambda create-function \
    --function-name enode-automation \
    --runtime python3.9 \
    --role arn:aws:iam::YOUR-ACCOUNT:role/enode-lambda-role \
    --handler lambda_function.lambda_handler \
    --zip-file fileb://enode-automation-lambda.zip \
    --timeout 900 \
    --memory-size 1024 \
    --layers arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:31 \
    --environment Variables='{S3_BUCKET_NAME=enode-automation-results}'
```

## Testing

### Test with AWS CLI
```bash
aws lambda invoke \
    --function-name enode-automation \
    --payload file://test-event.json \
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
