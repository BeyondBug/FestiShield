"""Provision and clean the isolated DynamoDB Local table. No cloud client."""

import time, os
from watch import TABLE, database


def create():
    db = database()
    try:
        db.create_table(
            TableName=TABLE,
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "scope", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "scope", "AttributeType": "S"}],
        )
    except db.exceptions.ResourceInUseException:
        pass
    db.get_waiter("table_exists").wait(
        TableName=TABLE, WaiterConfig={"Delay": 1, "MaxAttempts": 12}
    )


def sweep(now):
    db = database()
    for page in db.get_paginator("scan").paginate(TableName=TABLE, ConsistentRead=True):
        for row in page["Items"]:
            remaining = {
                k: v for k, v in row["entries"]["M"].items() if int(v["N"]) > now
            }
            if len(remaining) == len(row["entries"]["M"]):
                continue
            guard = dict(
                TableName=TABLE,
                ConditionExpression="#r = :r",
                ExpressionAttributeNames={"#r": "revision"},
                ExpressionAttributeValues={":r": row["revision"]},
            )
            try:
                if not remaining:
                    db.delete_item(Key={"scope": row["scope"]}, **guard)
                else:
                    row["entries"]["M"] = remaining
                    row["revision"] = {"S": os.urandom(12).hex()}
                    db.put_item(Item=row, **guard)
            except db.exceptions.ConditionalCheckFailedException:
                pass


if __name__ == "__main__":
    from pathlib import Path

    while True:
        try:
            create()
            sweep(int(time.time()))
            Path("/tmp/ready").touch()
            time.sleep(900)
        except Exception as err:
            Path("/tmp/ready").unlink(missing_ok=True)
            print("Waiting for DynamoDB Local:", type(err).__name__, flush=True)
            time.sleep(3)
