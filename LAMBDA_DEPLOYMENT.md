# AWS Lambda Deployment Guide for Enode Automation

## 📋 **Overview**

This Lambda function processes SQS messages containing Enode automation requests and performs web automation using Selenium.

## 🏗️ **Architecture**

```
.NET API → SNS (automate-enode-linking) → SQS → Lambda → S3 (Results)
```

## 📦 **Required AWS Resources**

### 1. **Chrome Lambda Layer**

You need a Lambda layer containing Chrome and ChromeDriver:

**Option A: Use Pre-built Layer**

- ARN: `arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:31`
- Contains: Chrome browser + ChromeDriver for Lambda

**Option B: Build Your Own Layer**

```bash
mkdir chrome-layer
cd chrome-layer
wget https://github.com/adieuadieu/serverless-chrome/releases/download/v1.0.0-57/stable-headless-chromium-amazonlinux-2.zip
unzip stable-headless-chromium-amazonlinux-2.zip
mkdir -p opt/chrome
mv headless-chromium opt/chrome/chrome
chmod +x opt/chrome/chrome

# Download ChromeDriver
wget https://chromedriver.storage.googleapis.com/114.0.5735.90/chromedriver_linux64.zip
unzip chromedriver_linux64.zip
mv chromedriver opt/
chmod +x opt/chromedriver

# Create layer zip
zip -r chrome-layer.zip opt/
```

### 2. **S3 Bucket**

```bash
aws s3 mb s3://enode-automation-results
```

### 3. **Lambda Function Configuration**

- **Runtime**: Python 3.9 or 3.10
- **Memory**: 1024 MB (minimum for Chrome)
- **Timeout**: 5 minutes (900 seconds)
- **Storage**: 1024 MB (for /tmp directory)

### 4. **Environment Variables**

```
S3_BUCKET_NAME=enode-automation-results
```

### 5. **IAM Role Permissions**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::enode-automation-results/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:GetQueueAttributes"
      ],
      "Resource": "arn:aws:sqs:*:*:enode-automation-queue"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "*"
    }
  ]
}
```

## 🚀 **Deployment Steps**

### 1. **Package Lambda Function**

```bash
# Create deployment package
mkdir lambda-package
cd lambda-package

# Copy Lambda function
cp ../lambda_function.py .

# Install Python dependencies
pip install -r ../lambda_requirements.txt -t .

# Create deployment zip
zip -r enode-automation-lambda.zip .
```

### 2. **Deploy with AWS CLI**

```bash
# Create Lambda function
aws lambda create-function \
    --function-name enode-automation \
    --runtime python3.9 \
    --role arn:aws:iam::YOUR-ACCOUNT:role/lambda-execution-role \
    --handler lambda_function.lambda_handler \
    --zip-file fileb://enode-automation-lambda.zip \
    --timeout 900 \
    --memory-size 1024 \
    --environment Variables='{S3_BUCKET_NAME=enode-automation-results}' \
    --layers arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:31

# Add SQS trigger
aws lambda create-event-source-mapping \
    --function-name enode-automation \
    --event-source-arn arn:aws:sqs:us-east-1:YOUR-ACCOUNT:enode-automation-queue \
    --batch-size 1
```

### 3. **Test the Function**

```bash
# Create test event
aws lambda invoke \
    --function-name enode-automation \
    --payload file://test-event.json \
    response.json
```

## 📝 **Input Message Format**

```json
{
  "EnodeEmail": "user@example.com",
  "EnodePassword": "password123",
  "Brand": "deye",
  "Subbrand": "solarman",
  "AuthUrl": "https://link.enode.com/..."
}
```

## 📤 **Output Structure**

Results are saved to S3 with the following structure:

```
s3://enode-automation-results/
├── results/
│   └── 2025-11-04T10:30:00.000Z/
│       └── request-id-123.json
├── screenshots/
│   └── 2025-11-04T10:30:00.000Z/
│       └── request-id-123/
│           ├── step1_enode_landing.png
│           ├── step2_after_continue.png
│           └── final_result.png
└── errors/
    └── 2025-11-04T10:30:00.000Z/
        └── failed-request-456.json
```

## 🔧 **Monitoring & Debugging**

### CloudWatch Logs

- Log group: `/aws/lambda/enode-automation`
- Monitor for errors and performance metrics

### S3 Results

- Successful automations → `results/` folder
- Failed automations → `errors/` folder
- Screenshots → `screenshots/` folder

### Key Metrics to Monitor

- Duration (should be under 300 seconds typically)
- Memory usage (should not exceed 1024 MB)
- Error rate
- Success rate of device detection

## 🛠️ **Troubleshooting**

### Common Issues:

1. **Chrome crashes** → Increase memory to 1536 MB
2. **Timeout errors** → Increase timeout to 900 seconds
3. **Screenshot failures** → Check S3 permissions
4. **Element not found** → Website structure changed, update selectors

### Debug Mode:

Set environment variable `DEBUG=true` to enable verbose logging.

## 📈 **Performance Optimization**

1. **Disable images/CSS** for faster loading
2. **Use specific selectors** to reduce search time
3. **Implement retry logic** for flaky elements
4. **Cache Chrome binary** in /tmp for subsequent invocations

## 🔒 **Security Considerations**

1. **Credentials** are passed via SQS (encrypted in transit)
2. **Screenshots** may contain sensitive data - consider encryption
3. **S3 bucket** should have proper access controls
4. **Lambda logs** may contain credentials - mask in production
