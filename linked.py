"""Compare user-selected items only. No cross-user lookups or persistent state."""

from collections import defaultdict
from decimal import Decimal
import re
import unicodedata
from detector import scan, credit_claim

LEVELS = ("Few indicators", "Review carefully", "High risk")
AMOUNT = re.compile(r"(?:₹|\brs\.?|\binr)\s*(\d[\d,]*(?:\.\d{1,2})?)(?!\d|\.\d)", re.I)
RUPEES = re.compile(r"(?<![\w.,])(\d[\d,]*(?:\.\d{1,2})?)\s*(?:rupees?\b|रुपये|रुपए)", re.I)
HANDLE = re.compile(
    r"[\w.+-]+@(?:ok\w+|ybl|paytm|ibl|axl|upi|apl|hdfcbank|sbi|icici|axisbank)\b(?!\.\w)",
    re.I,
)


def compare(messages):
    if (
        not isinstance(messages, list)
        or not 2 <= len(messages) <= 5
        or not all(isinstance(m, str) and m.strip() for m in messages)
        or sum(map(len, messages)) > 4000
    ):
        raise ValueError
    items = [scan(m) for m in messages]
    index = defaultdict(set)
    credits = []
    payments = []
    amounts = {}
    claims = {}
    findings = []

    def note(title, why, refs, severity):
        findings.append(
            dict(title=title, why=why, refs=sorted(set(refs)), severity=severity)
        )

    for i, (msg, item) in enumerate(zip(messages, items), 1):
        value = unicodedata.normalize("NFKC", msg).lower()
        pay = item["payment"]
        for host in item["hosts"]:
            index["Link host", host.rstrip(".")].add(i)
        if pay:
            if pay["pa"]:
                index["UPI address", pay["pa"].casefold()].add(i)
                payments.append(i)
            continue
        handles = set(HANDLE.findall(value))
        claims[i] = handles
        for handle in handles:
            index["UPI address", handle].add(i)
        if credit_claim(value):
            credits.append(i)
        amounts[i] = set(
            Decimal(x.replace(",", ""))
            for x in AMOUNT.findall(value) + RUPEES.findall(value)
            if len(x) < 20
        )
    if credits and payments:
        note(
            "A promised credit leads to a payment",
            "One item mentions money coming in. The UPI request would send money out if approved. Do not approve it to receive a refund.",
            credits + payments,
            2,
        )
    changes = {}
    requests = [items[i - 1]["payment"] for i in payments]
    if len(requests) > 1:
        recipients = {q["pa"].casefold() for q in requests}
        prices = {Decimal(q["am"]) if q["am"] else None for q in requests}
        if len(recipients) > 1 or len(prices) > 1:
            changes = dict(pa=len(recipients) > 1, am=len(prices) > 1)
            both = changes["pa"] and changes["am"]
            note(
                "Recipient and amount differ" if both else
                "Payment recipients differ" if changes["pa"] else "Payment amounts differ",
                "If these requests are for the same purchase, pause. Confirm the amount and bank-verified recipient in your payment app. A label in a QR code cannot verify the seller.",
                payments,
                2 if both and len(prices - {None}) > 1 else 1,
            )
    for p in payments:
        payment = items[p - 1]["payment"]
        if payment["am"]:
            price = Decimal(payment["am"])
            for i, values in amounts.items():
                if len(values) == 1 and price not in values:
                    note(
                        "Different amounts",
                        f"Item {i} mentions ₹{next(iter(values))}. Item {p} requests ₹{price}. Check the amount with the sender independently.",
                        [i, p],
                        1,
                    )
        for i, handles in claims.items():
            if len(handles) == 1 and payment["pa"].casefold() not in handles:
                note(
                    "Different UPI recipients",
                    f"The address in item {i} differs from the recipient in item {p}. Confirm the recipient through a known contact.",
                    [i, p],
                    1,
                )
    groups = [
        dict(kind=k, value=v, refs=sorted(refs))
        for (k, v), refs in index.items()
        if len(refs) > 1
    ]
    if groups:
        note(
            "Repeated destination",
            "The same host or UPI address appears more than once. This can also happen with legitimate services. It does not establish who sent the messages.",
            [n for g in groups for n in g["refs"]],
            1,
        )
    rank = max(
        [LEVELS.index(i["level"]) for i in items] + [f["severity"] for f in findings]
    )
    flow = None
    if payments and credits:
        incoming = credits[0]
        outgoing = payments[0]
        stated = amounts[incoming]
        flow = {
            "incoming": incoming,
            "outgoing": outgoing,
            "promised": str(next(iter(stated))) if len(stated) == 1 else None,
            "requested": items[outgoing - 1]["payment"]["am"] or None,
        }
    return dict(
        items=items,
        level=LEVELS[rank],
        findings=findings,
        groups=groups[:10],
        flow=flow,
        changes=changes,
    )
