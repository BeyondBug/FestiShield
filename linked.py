"""Compare user-selected items only. No cross-user lookups or persistent state."""

from collections import defaultdict
from decimal import Decimal
from urllib.parse import parse_qs
import re
import unicodedata
from detector import scan, credit_context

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
        credit = credit_context(value)
        if credit:
            credits.append(i)
            value = credit
        amounts[i] = set(
            Decimal(x.replace(",", ""))
            for x in AMOUNT.findall(value) + RUPEES.findall(value)
            if len(x) < 20
        )
    # Only draw one direction diagram when exactly one pair is supported.
    pairs = []
    for i in credits:
        for p in payments:
            req = items[p - 1]["payment"]
            query = parse_qs(messages[p - 1].partition("?")[2])
            note_text = " ".join(query.get("tn", []))
            if re.search(r"\b(?:invoice|rent|groceries|lunch|dinner|utility bill)\b", note_text, re.I):
                continue
            if claims[i] and claims[i] != {req["pa"].casefold()}:
                continue
            if len(amounts[i]) == 1 and req["am"] and Decimal(req["am"]) in amounts[i]:
                pairs.append((i, p))
    flow = None
    if len(pairs) == 1:
        incoming, outgoing = pairs[0]
        flow = dict(incoming=incoming, outgoing=outgoing,
                    promised=str(next(iter(amounts[incoming]))),
                    requested=items[outgoing - 1]["payment"]["am"])
        note(
            "A promised credit matches a payment amount",
            "If this QR was sent for the refund, approving it would send money out. A matching amount cannot verify the sender. Do not pay to receive money.",
            [incoming, outgoing], 2,
        )
    elif credits and payments:
        note(
            "Which payment belongs to this refund?",
            "There is no unique match. Edit the items and keep only the related request. Never approve a payment to receive a refund.",
            credits + payments, 1,
        )
    changes = {}
    requests = [items[i - 1]["payment"] for i in payments]
    if len(requests) > 1:
        recipients = {q["pa"].casefold() for q in requests}
        prices = {Decimal(q["am"]) if q["am"] else None for q in requests}
        if len(recipients) > 1 or len(prices) > 1:
            changes = dict(pa=len(recipients) > 1, am=len(prices) > 1)
            names = {q["pn"].strip().casefold() for q in requests}
            both = changes["pa"] and changes["am"] and len(names) == 1 and "" not in names and not credits
            note(
                "Recipient and amount differ" if changes["pa"] and changes["am"] else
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
                if i not in credits and len(values) == 1 and price not in values:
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
    return dict(
        items=items,
        level=LEVELS[rank],
        findings=findings,
        groups=groups[:10],
        flow=flow,
        changes=changes,
    )
