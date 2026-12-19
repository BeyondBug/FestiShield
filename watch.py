"""Optional seven-day watch. Only keyed fingerprints enter DynamoDB."""

import os
import re
import time
from hashlib import sha256

WATCH_SECONDS = 7 * 86400
LOCAL_DB = "http://database:8000"
TABLE = "FestiShieldWatch"
_client = None


def database():
    global _client
    if _client is None:
        import boto3
        from botocore.config import Config

        # Local-only endpoint. Never resolve a default AWS service URL.
        _client = boto3.client(
            "dynamodb",
            endpoint_url=LOCAL_DB,
            region_name="ap-south-1",
            aws_access_key_id="LocalOnly",
            aws_secret_access_key="LocalOnly",
            config=Config(
                connect_timeout=2, read_timeout=2, retries={"total_max_attempts": 1}
            ),
        )
    return _client


def watch_request(event, now=None):
    if os.environ.get("FESTI_LOCAL") != "1":
        return {"error": "Run the local AWS stack to use private watch."}
    action = event.get("watch")
    if action == "health":
        table = database().describe_table(TableName=TABLE)["Table"]
        return {
            "health": {
                "table": table["TableStatus"],
                "runtime": os.environ.get("AWS_EXECUTION_ENV", "Lambda Python"),
                "retention": WATCH_SECONDS // 86400,
            }
        }
    scope = event.get("scope")
    fingerprint = event.get("fingerprint")
    if not isinstance(scope, str) or not re.fullmatch("[0-9a-f]{64}", scope):
        return {"error": "Invalid watch identifier."}
    if action not in ("save", "forget", "list", "clear"):
        return {"error": "Unknown watch operation."}
    if action in ("save", "forget") and (
        not isinstance(fingerprint, str)
        or not re.fullmatch("[0-9a-f]{64}", fingerprint)
    ):
        return {"error": "Invalid destination fingerprint."}
    key = {"scope": {"S": sha256(scope.encode()).hexdigest()}}
    now = int(time.time()) if now is None else now
    db = database()
    if action == "clear":
        db.delete_item(TableName=TABLE, Key=key)
        return {"entries": []}
    # One bounded item per browser. Compare revisions to preserve concurrent edits.
    for _ in range(4):
        saved = db.get_item(TableName=TABLE, Key=key, ConsistentRead=True).get(
            "Item", {}
        )
        current = {
            k: int(v["N"])
            for k, v in saved.get("entries", {}).get("M", {}).items()
            if int(v["N"]) > now
        }
        if action == "list":
            return {
                "entries": [
                    {"fingerprint": k, "expires": v} for k, v in current.items()
                ]
            }
        if action == "save":
            if len(current) >= 40 and fingerprint not in current:
                return {"error": "Watch is full. Clear old entries before saving more."}
            current[fingerprint] = now + WATCH_SECONDS
        else:
            current.pop(fingerprint, None)
        guard = {
            "ConditionExpression": "attribute_not_exists(#rev)",
            "ExpressionAttributeNames": {"#rev": "revision"},
        }
        if saved:
            guard.update(
                ConditionExpression="#rev = :old",
                ExpressionAttributeValues={":old": saved["revision"]},
            )
        try:
            if current:
                db.put_item(
                    TableName=TABLE,
                    Item={
                        **key,
                        "revision": {"S": os.urandom(12).hex()},
                        "expires": {"N": str(max(current.values()))},
                        "entries": {
                            "M": {k: {"N": str(v)} for k, v in current.items()}
                        },
                    },
                    **guard,
                )
            else:
                db.delete_item(TableName=TABLE, Key=key, **guard)
            return {
                "entries": [
                    {"fingerprint": k, "expires": v} for k, v in current.items()
                ]
            }
        except db.exceptions.ConditionalCheckFailedException:
            continue
    return {"error": "Watch changed in another tab. Please try again."}
