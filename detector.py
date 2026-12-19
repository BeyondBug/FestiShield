import re, unicodedata
from urllib.parse import urlsplit, parse_qs
from sms_model import sms_vote
from language_weights import language_score


def instructions(text):
    """Remove specific safety phrases, keeping subsequent instructions intact."""
    secret = r"(?:(?:your |a |an )?(?:upi )?(?:otp|pin|password|passcode|cvv)\b)"
    negative = r"(?:never|do not|don.t|do not need to|don.t need to|do not ask you to|won.t ask you to)"
    # Keep the request verb when a supposed safety notice grants an exception.
    text = re.sub(
        rf"\b{negative} (?=(?:share|send|give|tell|disclose|forward)\b[^.!?;\n]{{0,90}}\b(?:except|apart from|other than|but me|but us)\b)",
        "",
        text,
    )
    # "Never" can govern several actions within a single clause.
    action = rf"(?:(?:share|send|enter|give|disclose) {secret}|scan (?:a |the |any )?qr(?: code)?|approve (?:a |the )?(?:upi )?payment)"
    text = re.sub(rf"\b{negative} {action}(?:, ?{action})*(?:,? (?:and|or|nor) {action})+", " ", text)
    for phrase in (
        rf"\b{secret} (?:kabhi (?:bhi )?)?(?:kisi ko )?share (?:mat|nahi|na) (?:karo|karein|karna)\b",
        r"(?:पिन|ओटीपी) (?:कभी )?साझा (?:न|मत) (?:करें|करना)",
        r"\bscan (?:kabhi )?(?:mat|nahi|na) (?:karo|karein|karna)\b",
        r"स्कैन (?:कभी )?(?:न|मत) (?:करें|करना)",
        rf"{negative} (?:give|tell|disclose|enter|share|send) (?:anyone |us |me )?{secret}",
        rf"{negative} (?:give (?:anyone )?remote access|install (?:this|our|the) app|send (?:a )?(?:photo|picture) of the code)",
        rf"{negative} scan (?:a |the )?qr(?: code)?",
        r"no (?:additional |delivery |shipping )?(?:fee|charge|advance payment)\b",
        r"\b(?:fee|charge) (?:is |was |has been )?(?:already )?paid\b",
        r"(?:पिन|ओटीपी) (?:न|मत) (?:डालें|भेजें|बताएं|दें)",
        rf"(?:never|do not|don.t) (?:share|enter|send) {secret}(?:(?:, | or | and ){secret})*",
        rf"{negative} (?:give|tell|disclose|share|send|forward) (?:it|this|that|them|this code|the code|these codes?)(?: to| with)? (?:anyone|anybody|any one|others|a caller|callers)",
        rf"no {secret} (?:is )?(?:needed|required)",
        rf"{secret} (?:is )?not (?:needed|required)",
    ):
        text = re.sub(phrase, " ", text)
    return text


def credit_context(text):
    """Return only clauses describing prospective credits, with their amounts."""
    text = re.sub(r"(?:https?://|upi://|www\.)\S+", " ", text.lower())
    text = re.sub(r"\brs\.(?=\s*\d)", "rs ", text)
    pending = []
    for part in re.split(r"[!?;।\n]|\.(?!\d)|\bbut\b", text):
        if re.search(r"\b(?:never|do not|don.t|no upi pin|not required|no need|not eligible|cannot)\b", part):
            continue
        part = re.sub(r"\b(?:no |without |non[- ]?)(?:cash ?back|refunds?)\b|\brefund policy\b", " ", part)
        if not re.search(
            r"\b(?:refund|cash ?back|receive money|paisa (?:wapas )?milega|paise (?:wapas )?milenge)\b|रिफ़?ंड|कैशबैक|(?:पैसे|वापस) मिलेंगे",
            part,
        ):
            continue
        settled = re.search(r"\b(?:credited|completed?|received|processed|deposited|refunded|issued|settled|paid|sent|successful)\b|आ गया है|मिल गया है", part)
        if re.search(r"\b(?:cancelled|canceled|denied|rejected)\b", part):
            continue
        # A later promise about a statement must not reopen a completed credit.
        future = settled and re.search(
            r"\b(?:will|shall|should|would|to be|due|pending|expected|not|yet to|tomorrow|soon)\b",
            part[:settled.start()],
        )
        if not settled or future:
            pending.append(part)
    return " ".join(pending)


def credit_claim(text):
    return bool(credit_context(text))


def scan(raw):
    if not isinstance(raw, str) or len(raw) > 4000 or not raw.strip():
        raise ValueError
    s = "".join(
        c for c in unicodedata.normalize("NFKC", raw) if unicodedata.category(c) != "Cf"
    ).lower()
    if not s.strip():
        raise ValueError
    hits = []

    def flag(pattern, title, why, points, source=s):
        match = re.search(pattern, source)
        if match:
            hits.append(dict(title=title, why=why, quote=match[0][:45], points=points))

    # The path or domain can name an unrelated category.
    prose = re.sub(r"(?:https?://|www\.)\S+", " ", s)
    context, step = next(
        (
            (name, tip)
            for p, name, tip in [
                (
                    "parcel|delivery|order will arrive|courier|package|डिलीवरी|पार्सल",
                    "Parcel delivery",
                    "Check tracking inside the store or courier app you already use.",
                ),
                (
                    "donat|charity|relief|दान",
                    "Charity appeal",
                    "Look up the organisation independently and confirm its donation channel.",
                ),
                (
                    "cashback|refund|upi|रिफ़?ंड|कैशबैक|पैसे प्राप्त|पैसे पाने|वापस मिलेंगे|paise paane|paisa wapas",
                    "Digital payment",
                    "Check your bank app directly. Receiving money does not require a UPI PIN.",
                ),
                (
                    "gift|prize|voucher|winner|इनाम",
                    "Gift or prize",
                    "Check rewards directly in the issuer’s official app.",
                ),
                (
                    "sale|discount|offer|shopping",
                    "Shopping offer",
                    "Find the seller independently and compare the offer there.",
                ),
            ]
            if re.search(p, prose)
        ),
        ("General message", "Confirm through a contact method you already trust."),
    )
    actionable = instructions(s)
    flag(
        r"(?:ওটিপি|পিন|পাসওয়ার্ড|otp|pin|password)\s*(?:টি\s*)?(?:দিন|বলুন|পাঠান|শেয়ার করুন|পাঠিয়ে দিন|pathan|din|bolun|share korun)(?![a-z]|\s+না)",
        "Request for a private code",
        "Keep one-time codes and payment PINs private, even if the sender claims to be support.",
        6,
        actionable,
    )
    flag(
        r"(?:টাকা পেতে|রিফান্ড পেতে|ক্যাশব্যাক পেতে|taka pete).{0,40}(?:স্ক্যান করুন|scan korun|পিন দিন)(?!\s+না)",
        "Payment disguised as a credit",
        "Do not approve an outgoing payment to receive money.",
        6,
        actionable,
    )
    flag(
        r"(?<!never )(?<!not )\b(?:send|share|enter|reply with) (?:your |the )?(?:verification |login |security |(?:six|6)[ -]digit )?code\b.{0,45}\b(?:refund|bank|account|cashback|verification)\b",
        "Verification code request",
        "Only use a verification code for an action you started. Do not send it to a caller or message sender.",
        6,
        actionable,
    )
    secret = re.search(r"\b(?:otp|cvv|password|pin|passcode)\b|ओटीपी|पिन", actionable)
    if secret:
        request = re.search(
            r"\b(?:send|tell|give|disclose|share|forward|enter|provide|reply|verify|receive|claim|refund|daalo|bhejo|batao)\b|भेज|बताओ|डाल",
            actionable,
        )
        if request or not re.search(
            r"do not share|never share|don.t share|कभी न", actionable
        ):
            hits.append(
                dict(
                    title="Sensitive information",
                    quote=secret[0],
                    why="Keep login codes and payment credentials private.",
                    points=6 if request else 3,
                )
            )
    flag(
        r"(?<!://)(?<!no )\bpay\b|\bfee\b|\bcharge\b|advance|transfer|भुगतान|पैसे भेजें",
        "Payment request",
        "An unexpected payment can be a way to collect money or card details.",
        4 if context in ("Parcel delivery", "Gift or prize") else 3,
        actionable,
    )
    flag(
        r"\burgent\w*|immediately|last chance|expires?|within \d+|right now|तुरंत|अभी|abhi",
        "Time pressure",
        "Short deadlines can push you to act before checking.",
        2,
    )
    flag(
        r"\bwon\b|winner|claim|free gift|cashback|[89]\d%|इनाम|जीता",
        "Reward bait",
        "Unexpected rewards or extreme discounts deserve a second check.",
        2,
    )
    flag(
        r"\bqr\b|क्यूआर|upi://|[\w.-]+@(?:ok\w+|ybl|paytm|ibl|axl|upi)\b",
        "Direct payment route",
        "Check the recipient separately before authorising any payment.",
        3,
        actionable,
    )
    flag(
        r"kyc|suspend\w*|blocked|verify your account|update address",
        "Account pressure",
        "Go directly to the provider to check for actual restrictions.",
        3,
    )
    flag(
        r"bit\.ly|tinyurl\.com|t\.co/|xn--|https?://[\d.]{7,}|https?://[^/\s]+@",
        "Obscured destination",
        "The visible address can hide where you would land.",
        3,
    )
    flag(
        r"https?://|www\.|\b[a-z0-9-]+\.(?:in|com|org|net|xyz|top|shop|example|invalid|ly)\b",
        "External link",
        "Links alone do not prove fraud. Avoid opening unverified destinations.",
        1,
    )
    flag(
        r"\.apk\b|install (?:this|our|the) app(?! from (?:the )?(?:official )?(?:app store|play store|google play))|screen shar(?:ing|e)|remote access",
        "Device access",
        "Do not install files or share your screen on request.",
        6,
        actionable,
    )
    flag(
        r"gift cards?.{0,42}(?:send|share|text|forward).{0,18}codes?\b|gift card (?:number|code|pin)|scratch (?:the )?card|send (?:a )?(?:photo|picture) of the code",
        "Gift card code",
        "Anyone who has a redemption code may spend the balance.",
        6,
        actionable,
    )
    flag(
        r"(?:claim|receive|get|collect|refund|cashback).{0,48}(?:scan|approve|upi pin)|(?:scan|approve).{0,48}(?:refund|receive|cashback|reward)|(?:रिफ़?ंड|कैशबैक|पैसे पाने|पैसे प्राप्त करने|paise paane).{0,45}(?:स्कैन|पिन|\bscan\b)(?! (?:न|मत))",
        "Payment disguised as a credit",
        "Scanning a payment QR and entering your UPI PIN sends money. A credit does not require your PIN.",
        6,
        actionable,
    )
    # A direct threat or a claimed authority coercing the recipient.
    threat = re.search(
        r"\byou(?: are|['’]re| have been| will be) (?:now )?(?:under digital arrest|digitally arrested)\b",
        prose,
    )
    if not threat and re.search(
        r"\b(?:cbi|enforcement directorate|narcotics|customs|cyber ?crime|trai|police|ed officer)\b",
        prose,
    ):
        directed = re.search(
            r"\b(?:you(?:['’]re| are| will be| face)|your (?:aadhaar|account|name|parcel|number))\b"
            r"[^.!?;]{0,80}\b(?:arrest(?:ed)?|money laundering|warrant|legal action)\b"
            r"|\b(?:arrest you|warrant (?:for|against) you)\b",
            prose,
        )
        demand = re.search(
            r"\b(?:transfer|deposit|pay|video call|stay on (?:the )?(?:call|line)|safe (?:rbi |government |secure )?account|verify)\b",
            prose,
        )
        if directed and demand:
            threat = directed
    if threat:
        hits.append(
            dict(
                title="Authority impersonation",
                quote=threat[0][:45],
                why="An arrest threat can pressure you to pay or stay on a call. Hang up and contact the agency through an independently verified number.",
                points=6,
            )
        )
    flag(
        r"forward (?:this )?to \d+|share (?:this )?with \d+",
        "Chain message",
        "A sharing quota can spread an unverified offer to your contacts.",
        3,
    )
    if (
        any(h["title"] == "Payment request" for h in hits)
        and context == "Parcel delivery"
        and re.search(
            r"http|\.[a-z]{2,}\b|\b(?:release|collect|redeliver)\b|पार्सल रुका", s
        )
    ):
        flag(
            r"parcel|courier|delivery|package|डिलीवरी|पार्सल",
            "Unexpected delivery fee",
            "A small payment can be used to collect card data. Verify the order first.",
            3,
        )
    payment = None
    upi = re.search(r"upi://pay\?[^\s]+", raw, re.I)
    if upi:
        query = parse_qs(upi[0].split("?", 1)[1], keep_blank_values=True)
        if (
            len(re.findall(r"upi://pay\?", raw, re.I)) != 1
            or any(len(query.get(k, [])) > 1 for k in ("pa", "am", "pn", "cu"))
            or not re.fullmatch(
                r"[a-zA-Z0-9._+-]{1,80}@[a-zA-Z0-9.-]{1,19}", query.get("pa", [""])[0]
            )
            or (
                "am" in query
                and not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", query["am"][0])
            )
            or ("cu" in query and query["cu"][0].upper() != "INR")
        ):
            flag(
                "upi://pay",
                "Ambiguous payment",
                "This request has conflicting or missing details. Do not rely on it.",
                6,
            )
            query = {}

        def safe_field(value):
            return "".join(c for c in value if unicodedata.category(c)[0] != "C")[:100]

        payment = {
            k: safe_field(query.get(k, [""])[0]) for k in ("pa", "pn", "am", "cu")
        }
        if payment["pa"] and credit_claim(s):
            flag(
                "upi://pay",
                "Credit paired with a payment request",
                "A UPI payment instruction sends money out if approved. Never approve it to collect a credit.",
                6,
            )
        if payment["pa"]:
            flag(
                "upi://pay",
                "Payment instruction",
                "This QR starts a payment to the address shown. A name in a QR is not proof of identity.",
                0,
            )
    hosts = []
    destinations = []
    for link in re.finditer(r"(?:https?://|www\.)[^\s<>]+", s):
        try:
            address = link[0].rstrip(".,!)")
            parts = urlsplit(address if "://" in address else "//" + address)
            host = parts.hostname
            if host and len(host) <= 253 and len(destinations) < 6:
                if host not in hosts:
                    hosts.append(host)
                notes = []
                if parts.username is not None:
                    notes.append("Text before @ is not the destination.")
                if parts.scheme == "http":
                    notes.append("This address uses unencrypted HTTP.")
                if not host.isascii() or "xn--" in host:
                    notes.append(
                        "Internationalized domain. Check each character carefully."
                    )
                if parts.query:
                    notes.append("Query values hidden to protect your privacy.")
                if host in ("bit.ly", "tinyurl.com", "t.co", "shorturl.at"):
                    notes.append("Short link. Its final destination is unknown.")
                destinations.append(
                    dict(host=host, scheme=parts.scheme or "unspecified", notes=notes)
                )
            else:
                continue
        except ValueError:
            pass
    model = "Not applicable" if upi and upi[0] == raw.strip() else sms_vote(s)
    score = None if upi else language_score(s)
    bengali = len(re.findall(r"[অ-হ]", prose)) >= 4
    supported = score is not None and (bengali or len(re.findall("[a-z]", prose)) >= 10)
    signs = {hit["title"] for hit in hits}
    # A classifier vote alone cannot establish a scam. Require an action and
    # a separate link or payment signal for the stronger warning.
    action = re.search(
        r"\b(?:click|verify|unlock|redeem|claim|login|update|confirm|register|apply|collect|visit|log in|activate|signin|reset|korun|koren)\b|ক্লিক|যাচাই|লগইন|আপডেট|নিশ্চিত|করুন|লিংকে|প্রবেশ",
        prose,
    )
    linked_action = action and signs.intersection(
        {"External link", "Payment request", "Direct payment route"}
    )
    intent = re.search(
        r"\b(?:account|bank|wallet|card|bonus|reward|refund|prize|winner|won|suspended|blocked|password|login|verify|payment|parcel|delivery|fee|loan|cash|kyc|bkash|nagad|taka|otp|pin|gift|claim)\b"
        r"|ব্যাংক|অ্যাকাউন্ট|একাউন্ট|কার্ড|ঋণ|বিকাশ|নগদ|টাকা|পুরস্কার|লটারি|পাসওয়ার্ড|বোনাস|লগইন|ওটিপি|যাচাই",
        prose,
    )
    suspicious = supported and score >= (0.3 if signs or intent or bengali else 1.5)
    if suspicious:
        strong = bool(linked_action and intent and score >= 1.5)
        hits.append(dict(
            title="Suspicious request" if strong else "Possible phishing language",
            quote=action[0] if strong else "Multilingual classifier",
            why=(
                "The message asks you to act through a link or payment route and resembles phishing texts. Open the official app independently."
                if strong else
                "The wording resembles multilingual phishing examples. Confirm the request through a contact you already know."
            ),
            points=5 if strong else 1,
        ))
    if model == "Scam-like":
        hits.append(
            dict(
                title="Spam-like wording",
                quote="SMS classifier",
                why="Similar language occurred in labelled spam texts. This is supporting evidence only.",
                points=2,
            )
        )
    total = sum(h["points"] for h in hits)
    if model == "Limited vocabulary" and bengali and supported:
        model = "Multilingual check"
    if suspicious and model != "Scam-like":
        model = "Possible phishing"
    return dict(
        level="High risk"
        if total >= 6
        else "Review carefully"
        if total or model == "Limited vocabulary"
        else "Few indicators",
        context=context,
        step=step,
        model=model,
        hits=hits,
        payment=payment,
        hosts=hosts[:6],
        destinations=destinations,
    )


def handler(event, context):
    if isinstance(event, dict) and "watch" in event:
        from watch import watch_request

        try:
            return watch_request(event)
        except Exception:
            return {"error": "Watch unavailable. Scanning still works."}
    try:
        if "messages" in event:
            from linked import compare

            return compare(event["messages"])
        return scan(event.get("message"))
    except (ValueError, AttributeError, TypeError):
        return {"error": "Enter 1–4,000 characters."}
