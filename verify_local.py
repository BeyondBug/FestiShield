"""Run inside the retention container with 'docker compose exec -T retention python - < verify_local.py'."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import time
from watch import database, TABLE, WATCH_SECONDS, watch_request
from local_db import sweep

scope = os.urandom(32).hex()
db = database()
key = {"scope": {"S": sha256(scope.encode()).hexdigest()}}


def invoke(action, fp=None, now=None):
    return watch_request(dict(scope=scope, watch=action, fingerprint=fp), now)


def row():
    return db.get_item(TableName=TABLE, Key=key, ConsistentRead=True).get("Item", {})


try:
    sample = os.urandom(32).hex()
    assert invoke("list") == {"entries": []}
    assert "error" in invoke("save", "never-store-this.example")
    assert not row()
    start = int(time.time())
    invoke("save", sample, start - WATCH_SECONDS)
    assert not invoke("list", now=start)["entries"]
    assert row()
    sweep(start)
    assert not row()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda k: invoke("save", k), [sample, os.urandom(32).hex()])
        )
    assert all("entries" in r for r in results)
    assert len(invoke("list")["entries"]) == 2
    assert watch_request({"scope": os.urandom(32).hex(), "watch": "list"}) == {
        "entries": []
    }
    assert set(row()) == {"scope", "revision", "expires", "entries"}
    assert len(invoke("forget", sample)["entries"]) == 1
    print(
        "DynamoDB Local passed: schema, invalid input, isolation, concurrent updates, expiry, sweep and deletion."
    )
finally:
    invoke("clear")
    assert not row()
