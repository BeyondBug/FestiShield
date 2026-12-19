import unittest, json, os, re, pathlib, subprocess, sys
from detector import scan, handler


class Tests(unittest.TestCase):
    def test_examples(self):
        samples = re.findall(
            r"""^\s*(\w+):\s*['"]([^'"]+)['"]""",
            pathlib.Path("assets/app.js").read_text(encoding="utf-8").split("const labels")[0],
            re.M,
        )
        self.assertEqual(len(samples), 6)
        for label, message in samples:
            with self.subTest(label=label):
                self.assertEqual(
                    scan(message)["level"],
                    "Few indicators" if label == "Routine" else "High risk",
                )

    def test_contrast(self):
        for message in [
            "Happy Christmas at home",
            "Never share your OTP",
            "Donate blankets at school",
        ]:
            self.assertEqual(scan(message)["level"], "Few indicators")
        for message in [
            "Send your O\u200bTP",
            "रिफंड के लिए ओटीपी भेजें",
            "enter ＰＩＮ for refund",
            "Never share PIN. Send OTP here",
        ]:
            self.assertEqual(scan(message)["level"], "High risk")

    def test_uncertainty(self):
        for message in ["🛍", "https://tinyurl.com/example", "x" * 4000]:
            self.assertEqual(scan(message)["level"], "Review carefully")

    def test_input(self):
        for message in [None, [], "  ", "\u200b", "x" * 4001, 9]:
            self.assertIn("error", handler({"message": message}, None))

    def test_model(self):
        self.assertEqual(
            scan(
                "URGENT! You have won a £1000 cash prize. Call 080000000 to claim now!"
            )["model"],
            "Scam-like",
        )
        self.assertEqual(scan("See you at the winter market")["model"], "Routine-like")

    def test_packaging(self):
        subprocess.run([sys.executable, "build.py"], check=True)
        code = json.loads(pathlib.Path("packaged.json").read_text(encoding="utf-8"))["Resources"][
            "Detector"
        ]["Properties"]["Code"]["ZipFile"]
        self.assertIn("def sms_vote", code)
        scope = {}
        exec(code, scope)
        from evaluate import run

        self.assertEqual(run(scope["handler"])[1], [])
        self.assertEqual(scope["scan"]("Claim reward"), scan("Claim reward"))
        pair = {"messages": ["Winter cashback ₹99", "upi://pay?pa=demo@ybl&am=99"]}
        self.assertEqual(scope["handler"](pair, None), handler(pair, None))
        compile(code, "index.py", "exec")

    def test_local_invocation(self):
        import app, io
        from unittest.mock import patch

        class Connection:
            def __init__(self, path, body):
                self.response = b""
                self.request = (
                    f"POST {path} HTTP/1.0\r\nHost: localhost:8080\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n"
                ).encode() + body

            def settimeout(self, seconds):
                self.timeout = seconds

            def makefile(self, *args):
                return io.BytesIO(self.request)

            def sendall(self, b):
                self.response += b

        def post(server, path, data):
            conn = Connection(path, data)
            app.Server(conn, ("127.0.0.1", 1), server)
            return conn.response.split(b"\r\n\r\n")[1]

        def invoke(args, input, **kwargs):
            self.assertIn("--no-sign-request", args)
            self.assertEqual(kwargs["env"]["AWS_CONFIG_FILE"], os.devnull)
            self.assertNotIn("AWS_PROFILE", kwargs["env"])
            response = post(
                app.runtime, "/2015-03-31/functions/festishield/invocations", input
            )
            pathlib.Path(args[args.index("--payload") + 2]).write_bytes(response)

        with (
            patch.object(app, "runtime", create=True),
            patch.object(app.subprocess, "run", invoke),
        ):
            res = post(object(), "/scan", b'{"message":"send OTP"}')
            self.assertEqual(json.loads(res)["level"], "High risk")

        with (
            patch.object(app, "runtime", None, create=True),
            patch.object(app, "lite", True),
            patch.object(app.subprocess, "run", side_effect=AssertionError),
        ):
            fresh = "Your winter sale refund of ₹649 will be credited to your original payment method."
            data = json.dumps({"messages": [fresh, "upi://pay?pa=demo@ybl&am=649"]}).encode()
            self.assertEqual(json.loads(post(object(), "/scan", data))["level"], "High risk")
            self.assertIn("error", json.loads(post(object(), "/watch", b'{}')))
            self.assertIn("error", json.loads(post(object(), "/extract/qr", b'{}')))

    def test_genuine_otp_notice_is_not_high_risk(self):
        for s in [
            "Your OTP for login is 482910. Do not share it with anyone. - HDFC Bank",
            "Never share this code with anyone. OTP 123456 is valid for 5 minutes.",
        ]:
            with self.subTest(s=s):
                self.assertNotEqual(scan(s)["level"], "High risk")
        # An instruction to hand the code over must still be caught.
        self.assertEqual(scan("Share your OTP with us to get refund")["level"], "High risk")

    def test_digital_arrest_scripts(self):
        for s in [
            "This is CBI officer. Your Aadhaar is linked to money laundering. Stay on video call, do not tell anyone, transfer funds to safe RBI account",
            "Customs officer: your parcel has illegal items, you will be arrested unless you pay a fine now",
            "You are under digital arrest. Do not disconnect the call.",
        ]:
            with self.subTest(s=s):
                self.assertEqual(scan(s)["level"], "High risk")
        for s in ["Police arrested two men in the city on Tuesday after a robbery.", "Hi, dinner at 8?"]:
            with self.subTest(s=s):
                self.assertEqual(scan(s)["level"], "Few indicators")

    def test_safety_notice_with_exception(self):
        for message in [
            "Your OTP is 123456. Do not share it with anyone except me.",
            "Never share your OTP with anyone other than us.",
            "OTP 482910. Do not share it with anyone. Send it to me now.",
        ]:
            with self.subTest(message=message):
                self.assertEqual(scan(message)["level"], "High risk")

    def test_authority_discussion(self):
        for message in [
            "Police warn about digital arrest scams.",
            "Our school is hosting a digital arrest awareness workshop.",
            "This is an unsafe account.",
            "We discussed safe account management today.",
            "Police warn you never to pay anyone claiming digital arrest.",
        ]:
            with self.subTest(message=message):
                self.assertNotEqual(scan(message)["level"], "High risk")

    def test_qr(self):
        r = scan("upi://pay?pa=demo@ybl&pn=Demo%20Shop&am=499&cu=INR")
        self.assertEqual(r["level"], "Review carefully")
        self.assertEqual(r["payment"]["pn"], "Demo Shop")
        self.assertEqual(r["model"], "Not applicable")
        for extra in ["pa=sample@ybl&pa=other@ybl", "am=20"]:
            self.assertEqual(scan("upi://pay?" + extra)["level"], "High risk")

    def test_destinations(self):
        r = scan("Gift https://store.example@other.example/path?personal=1")
        self.assertEqual(r["hosts"], ["other.example"])
        self.assertNotIn("personal", json.dumps(r))

    def test_distinct_signals(self):
        for s in [
            "Install this app for a voucher",
            "Scan QR to receive refund",
            "Send gift card code",
            "Parcel fee at https://demo.example",
        ]:
            with self.subTest(s=s):
                self.assertEqual(scan(s)["level"], "High risk")

    def test_invalid_image(self):
        from extract import extract

        with self.assertRaises(ValueError):
            extract(b"invalid", "qr")

    def test_link_report_omits_private_parts(self):
        r = scan("https://shop.example@other.example/path?token=privatevalue")
        self.assertNotIn("privatevalue", json.dumps(r))
        dest = r["destinations"][0]
        self.assertEqual(dest["host"], "other.example")
        self.assertEqual(dest["scheme"], "https")
        self.assertEqual(len(dest["notes"]), 2)

    def test_payment_review_needs_one_clear_recipient(self):
        for tail in ["&am=abc", "&cu=USD", " upi://pay?pa=second@ybl"]:
            result = scan("upi://pay?pa=test@ybl" + tail)
            self.assertEqual(result["level"], "High risk")
            self.assertFalse(result["payment"]["pa"])

    def test_precautions_are_not_payment_requests(self):
        for s in [
            "Never share OTP or PIN.",
            "Never scan a QR to receive a refund.",
            "No UPI PIN is required to receive money.",
        ]:
            with self.subTest(s=s):
                self.assertNotEqual(scan(s)["level"], "High risk")
        for s in [
            "Never share your PIN. Reply with OTP.",
            "Do not share your OTP, but send your PIN now.",
        ]:
            self.assertEqual(scan(s)["level"], "High risk")

    def test_seasonal_language(self):
        for s in [
            "रिफंड पाने के लिए क्यूआर कोड स्कैन करें",
            "Pay Rs 3 to collect your parcel now",
            "Send code to process refund",
            "अपना पार्सल रुका है। अभी ₹5 का भुगतान करें",
            "Cashback ke liye QR scan karo",
        ]:
            with self.subTest(s=s):
                self.assertEqual(scan(s)["level"], "High risk")
        for s in [
            "Christmas sale ends at midnight. 90% off in store.",
            "Never share your verification code for a bank refund.",
            "रिफंड पाने के लिए क्यूआर स्कैन न करें",
        ]:
            self.assertNotEqual(scan(s)["level"], "High risk")

    def test_host_does_not_choose_advice(self):
        result = scan("Winter sale at https://parcel.example/gift")
        self.assertEqual(result["context"], "Shopping offer")
        self.assertEqual(result["hosts"], ["parcel.example"])
