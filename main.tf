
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
