"""
Optional AWS Lambda entry point.
Package dependencies and deploy this handler using AWS Lambda + API Gateway.
This is a minimal health-check/sample handler; adapt routes and configure
permissions, timeout, memory, environment variables and API Gateway separately.
"""
import json
from ml_engine import run_demo_ml_workload

def lambda_handler(event, context):
    result = run_demo_ml_workload()
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({
            "message": "Serverless AI workload executed",
            "result": result
        })
    }
