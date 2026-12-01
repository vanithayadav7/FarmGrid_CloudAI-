def estimate_lambda_cost(request_count, memory_mb, duration_seconds):
    """
    Illustrative AWS Lambda on-demand estimate using common example rates:
    $0.20 per 1 million requests and $0.0000166667 per GB-second.
    This excludes free tier, data transfer, API Gateway, logs, storage, taxes,
    and regional/price changes. Confirm current AWS pricing before use.
    """
    requests_cost = (request_count / 1_000_000) * 0.20
    gb_seconds = (memory_mb / 1024) * duration_seconds * request_count
    compute_cost = gb_seconds * 0.0000166667
    return round(requests_cost + compute_cost, 8)
