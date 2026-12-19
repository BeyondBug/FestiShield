"""Build a narrated demo from browser.cjs captures and real AWS CLI output."""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os, sys, json, subprocess as sp, tempfile, textwrap, wave, shutil

shots = Path(sys.argv[1])
voice = Path(sys.argv[2]).absolute()
scenes = [
    (
        "home",
        "A winter refund",
        "A winter refund text arrives. Then comes a payment code. Can your family tell which way the money will go? Beyond Bug built Festi Shield to check the whole conversation.",
    ),
    (
        "compare",
        "Read them together",
        "Add the original message and the payment code. Compare up to five related items in one check. We also look for a changed price, a different recipient, or a reused website.",
    ),
    (
        "linked",
        "Follow the money",
        "The first message promises 499 rupees. The code asks you to send 499 rupees. Neither item looked high risk alone. Together, the opposite payment direction triggers a warning.",
    ),
    (
        "imageInput",
        "Start with a screenshot",
        "Paste a message or upload a screenshot. The text is read on your device. You can correct mistakes and mask common private details before checking.",
    ),
    (
        "imageResult",
        "See the clues",
        "Here a parcel fee, time pressure, and link combine into a high risk warning. Check the order in your shopping app. The scanner never visits the link.",
    ),
    (
        "repeat",
        "A familiar address",
        "Choose Watch for seven days. A winter sale uses the same website as the parcel fee. A match is a reason to check again, not proof of fraud.",
    ),
    (
        "awsLocal",
        "Private by choice",
        "This live check reaches the Lambda emulator and Dynamo D B Local. Only keyed fingerprints and expiry metadata enter the local watch table. No message history is stored.",
    ),
    (
        "qrResult",
        "Check the payee",
        "Here the code requests four hundred and ninety nine rupees. The displayed name is unverified. A payment request alone does not prove fraud.",
    ),
    (
        "replacement",
        "A replacement QR",
        "Both codes say Winter Market. The second changes the recipient and raises the price from four hundred fifty to four thousand five hundred rupees.",
    ),
    (
        "refundCard",
        "Warn your family",
        "Save a card in English and Hindi to share with family. It leaves out the original link, message and payment details.",
    ),
    (
        "help",
        "Act quickly",
        "If someone has already paid, our India checklist points them to their bank and the national fraud helpline. Other checklists cover shared codes and installed apps.",
    ),
    (
        "practice",
        "Practice together",
        "Try six short decisions with your family. You get an explanation after every choice. No sign in, no score history, and no messages sent.",
    ),
    (
        "how",
        "Measure the limits",
        "We trained a small classifier on historical text messages. It caught 109 of 124 spam texts in our test split. This measures spam, not modern fraud. Rules check for payment tricks separately.",
    ),
    (
        "aws",
        "Build with AWS",
        "The A W S command line tool packages our Cloud Formation handler and invokes it inside the official Lambda runtime image. Both containers use a private network. The demo needs no cloud credits.",
    ),
    (
        "mobile",
        "Check before paying",
        "This is Festi Shield on a mobile screen. A few seconds of checking can help a whole family pause before paying.",
    ),
]


def run(args):
    return sp.check_output(args, text=True).strip()


def font(size, bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/noto/NotoSans-" + ("Bold" if bold else "Regular") + ".ttf",
        size,
    )


def render(folder):
    build = run(["python3", "build.py"])
    code = json.loads(Path("packaged.json").read_text())["Resources"]["Detector"][
        "Properties"
    ]["Code"]["ZipFile"]
    script = folder / "index.py"
    script.write_text(code)
    output = run(
        [
            sys.executable,
            "-c",
            """import runpy,sys
r=runpy.run_path(sys.argv[1])['handler']({'message':'Send OTP to claim a voucher'},None)
print(r['level'], '/', r['context'])
print(r['step'])""",
            str(script),
        ]
    )
    lines = [
        "AWS CLI   /   local build",
        run(["aws", "--version"]).split(" Linux")[0],
        "",
        "1   Browser → local bridge → AWS CLI",
        "aws lambda invoke --function-name function",
        "--endpoint-url http://<private Docker address>:8080",
        "",
        "2   Package the Lambda source and model",
        "aws cloudformation package",
        build.splitlines()[0],
        "",
        "3   Test the packaged handler locally",
        "“Send OTP to claim a voucher”",
        *output.splitlines(),
        "",
        "No live cloud deployment",
    ]
    txt = folder / "script.txt"
    txt.write_text("\n".join(s[2] for s in scenes))
    sp.run(
        [
            "piper",
            "-m",
            str(voice),
            "-i",
            str(txt),
            "-d",
            str(folder),
            "--length-scale",
            "1.04",
        ],
        check=True,
    )
    audio = sorted(folder.glob("*.wav"))
    assert len(audio) == len(scenes), len(audio)
    listing = []
    full = wave.open(str(folder / "full.wav"), "wb")
    for index, (shot, title, caption) in enumerate(scenes):
        with wave.open(str(audio[index])) as a:
            if index == 0:
                full.setparams(a.getparams())
            rate = a.getframerate()
            n = a.getnframes()
            full.writeframes(a.readframes(n) + bytes(2 * rate))
        im = Image.new("RGB", (1920, 1080), "#10284b")
        d = ImageDraw.Draw(im)

        def label(x, y, s, sz, color="#fff9ef", bold=False):
            d.text((x, y), s, font=font(sz, bold), fill=color)

        label(49, 53, "FestiShield", 52, bold=True)
        label(52, 139, "BEYONDBUG    /    WINTER HACKS", 21, "#abd8ff", True)
        y = 245
        for part in textwrap.wrap(title, 19):
            label(49, y, part, 39, "#ffbb83", True)
            y += 57
        y += 24
        for part in textwrap.wrap(caption, 26):
            label(52, y, part, 29)
            y += 43
        assert y <= 984, (shot, y)
        label(53, 983, f"{index + 1:02}   /   {len(scenes)}", 23, "#abd8ff", True)
        d.rounded_rectangle((530, 56, 1870, 1024), radius=26, fill="#f4f7fb")
        if shot == "aws":
            for j, line in enumerate(lines):
                d.text(
                    (590, 108 + j * 52),
                    line,
                    font=font(30, j in [0, 3, 7, 11]),
                    fill="#10284b",
                )
        else:
            sequence = shots / shot
            if shot in ("compare", "linked") and (sequence / "count").exists():
                count = int((sequence / "count").read_text())
                frames = [sequence / f"{i:03}.jpg" for i in range(count)]
            else:
                frames = [shots / (shot + ".png")]
        duration = 1 + n / rate
        if shot == "aws":
            frames = [None]
        interval = duration * 0.48 / len(frames)
        for i, source in enumerate(frames):
            frame = im.copy()
            if source:
                pic = Image.open(source).convert("RGB")
                if shot in ("awsLocal", "help", "how", "refundCard", "practice"):
                    pic = pic.crop((385, 55, 1055, 945))
                if shot == "repeat":
                    pic = pic.crop((144, 210, 1296, 945))
                pic.thumbnail((1340, 954), Image.Resampling.LANCZOS)
                frame.paste(pic, (1200 - pic.width // 2, 540 - pic.height // 2))
            path = folder / f"{index}-{i}.png"
            frame.save(path, compress_level=1)
            hold = interval if i < len(frames) - 1 else duration - i * interval
            listing.append(f"file '{path}'\nduration {hold:.6f}\n")
    full.close()
    (folder / "list").write_text("".join(listing) + f"file '{path}'\n")
    sp.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(folder / "list"),
            "-i",
            str(folder / "full.wav"),
            "-vf",
            "fps=12",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            "-shortest",
            "-movflags",
            "+faststart",
            "FestiShield.mp4",
        ],
        check=True,
    )


with tempfile.TemporaryDirectory() as tmp:
    render(Path(tmp))
