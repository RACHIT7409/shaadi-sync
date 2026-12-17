"""Baithak API Lambda: routes HTTP API requests."""
import json
import os

import boto3

TABLE_NAME = os.environ["TABLE_NAME"]
table = boto3.resource("dynamodb").Table(TABLE_NAME)


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }


def health(event):
    # Proves the Lambda can reach DynamoDB, not just that it runs.
    table.load()
    return _response(200, {
        "status": "ok",
        "service": "baithak",
        "table_status": table.table_status,
    })


ROUTES = {
    "GET /health": health,
}


def handler(event, context):
    route = event.get("routeKey", "")
    fn = ROUTES.get(route)
    if fn is None:
        return _response(404, {"error": f"No route for {route}"})
    try:
        return fn(event)
    except Exception as exc:  # last-resort guard: never leak a stack trace
        print(f"ERROR in {route}: {exc!r}")
        return _response(500, {"error": "Internal error"})
