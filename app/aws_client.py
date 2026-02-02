import boto3
import os

# Configuration: Defaults to LocalStack if not specified
LOCALSTACK_URL = os.getenv("LOCALSTACK_URL", "http://localhost:4566")
REGION = os.getenv("AWS_REGION", "us-east-1")

def get_sqs_client():
    """
    Returns a synchronous SQS client configured for LocalStack.
    """
    return boto3.client(
        "sqs",
        endpoint_url=LOCALSTACK_URL,
        region_name=REGION,
        # Dummy credentials required by Boto3 to sign requests locally
        aws_access_key_id="test",
        aws_secret_access_key="test"
    )

def get_dynamo_client():
    """
    Returns a synchronous DynamoDB client configured for LocalStack.
    """
    return boto3.client(
        "dynamodb",
        endpoint_url=LOCALSTACK_URL,
        region_name=REGION,
        aws_access_key_id="test",
        aws_secret_access_key="test"
    )