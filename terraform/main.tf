variable "slack_webhook_url" {
  description = "URL do Webhook do Slack - Valor injetado via tfvars"
  type        = string
  sensitive   = true # Isso esconde o valor nos logs do terminal
}

provider "aws" {
  region = "us-east-1"
}

data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "lambda_function.py"
  output_path = "lambda_function_payload.zip"
}

resource "aws_iam_role" "lambda_finops_role" {
  name = "lambda_finops_role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy" "finops_permissions" {
  name = "finops_permissions"
  role = aws_iam_role.lambda_finops_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action   = ["ce:GetCostAndUsage", "ce:GetDimensionValues"]
        Effect   = "Allow"
        Resource = "*"
      },
      {
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Effect   = "Allow"
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

resource "aws_lambda_function" "finops_bot" {
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  function_name    = "BotFinOpsSlack"
  role             = aws_iam_role.lambda_finops_role.arn
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.12"
  timeout          = 30

  environment {
    variables = {
      # Referência para a variável definida no topo
      SLACK_URL = var.slack_webhook_url 
    }
  }
}

resource "aws_cloudwatch_event_rule" "weekly_check" {
  name                = "weekly-finops-check"
  description         = "Dispara o bot de custos toda segunda-feira"
  schedule_expression = "cron(0 12 ? * MON *)"
}

resource "aws_cloudwatch_event_target" "run_bot_weekly" {
  rule      = aws_cloudwatch_event_rule.weekly_check.name
  target_id = "lambda"
  arn       = aws_lambda_function.finops_bot.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.finops_bot.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.weekly_check.arn
}