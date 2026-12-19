"""Render the Playwright walkthrough with speech-synced open captions and SRT."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from functools import lru_cache
import json, subprocess, sys, tempfile, wave

shots = Path(sys.argv[1])
voice = Path(sys.argv[2]).resolve()
boxes = json.loads((shots / "boxes.json").read_text())
# A shot, a camera target in CSS pixels, caption, and optional recorded press.
scenes = [
    ("intro", None, "Your winter refund is ready. Then the seller sends a QR code."),
    ("intro", None, "Both say ₹499. If you approve it, who pays whom?"),
    ("home", (15, 15, 1230, 304), "We’re BeyondBug. We built FestiShield for families shopping during winter sales."),
    ("home", "#compare", "Choose Check related messages to see the offer and the payment together."),
    ("editor", (95, 543, 656, 142), "Here’s the text. The shop says it owes me ₹499."),
    ("editor", ".source:nth-child(2)", "I loaded the QR image. The scanner read it locally without opening a payment app."),
    ("editor", (63, 818, 720, 241), "I check the extracted details, then compare the two items.", "submit"),
    ("message", "#singleItems details:first-child", "First, the message on its own. Few indicators. There’s no link or demand for a code."),
    ("request", "#singleItems details:last-child", "The second item says Review carefully. It’s a payment request."),
    ("request", (94, 1191, 730, 215), "It names a payee and an amount. Those details alone can’t tell us who sent it."),
    ("decision", (55, 407, 1150, 532), "Together, the verdict changes to High risk. Follow the two arrows."),
    ("decision", (100, 596, 500, 146), "The blue arrow shows the promise. The seller sends ₹499 to me."),
    ("decision", (662, 596, 500, 146), "The red arrow shows what approval would do. I would send ₹499 to the payee."),
    ("decision", ".moneyFlow", "The amount matches, but the direction is reversed. I won’t approve this payment."),
    ("decision", "#findings", "I’ll open the shopping app myself and check the refund against my order."),
    ("decision", "#systemView", "What ran that comparison? Let’s check the local AWS tools."),
    ("health", "#modal", "This is a live health check. Everything in this demo runs on this computer."),
    ("health", ".healthStep:nth-child(3)", "The AWS CLI invokes the packaged detector inside the Lambda Runtime Interface Emulator."),
    ("health", ".healthStep:last-child", "DynamoDB Local reports an active table. Here’s what we use it for."),
    ("decision", (89,939,732,127), "I want to know if this payment address turns up again."),
    ("decision", "#watchCase button", "I choose Watch for 7 days.", "save"),
    ("saved", (89,939,732,127), "The browser saves a keyed fingerprint in the local table. The original message stays out."),
    ("second", "#sources", "After a reload, I try a new message. This time the refund will be credited later."),
    ("repeat", "#caseVerdict", "The promise is still about money coming in. The same QR still asks me to pay."),
    ("repeat", (89,939,732,127), "FestiShield recognizes the saved address. A repeat is a clue, not proof of fraud."),
    ("repeat", "#watchCase button", "I can remove that fingerprint by selecting Forget.", "forget"),
    ("forgot", "#watchCase", "The watch button is back. Let’s verify that the entry is gone."),
    ("empty", "#modal", "Private watch now shows no saved destinations for this browser."),
    ("forgot", "#caseFamily", "I want to warn my family without forwarding the QR code.", "share"),
    ("family", "#modal", "The family card gives the same advice in English and Hindi."),
    ("card", None, "It leaves out the original message, the amount and the payment address."),
    ("card", None, "Before approving a refund request, ask one question. Which way would my money go?"),
]
chapters = [(0, "The winter refund"), (2, "Check the two items"), (7, "Read each verdict"),
            (10, "Follow the money"), (15, "AWS on this device"), (19, "Private watch"),
            (28, "Share the advice")]
navy, ink, white = "#0b2243", "#112e54", "#ffffff"


@lru_cache(None)
def font(size, bold=False):
    face = "Bold" if bold else "Regular"
    return ImageFont.truetype(f"/usr/share/fonts/noto/NotoSans-{face}.ttf", size)


def label(d, x, y, s, size, fill=white, bold=False, anchor="lm"):
    d.text((x, y), s, font=font(size, bold), fill=fill, anchor=anchor)


@lru_cache(3)
def image(name):
    return Image.open(shots / name).convert("RGB")


def target(name, area):
    x, y, w, h = boxes[name][area] if isinstance(area, str) else area
    if name in ("health", "empty", "family") and area == "#modal":
        return (x-5, y-5, w+10, h+10)
    if area in ("#watchCase button", "#caseFamily", "#systemView"):
        x = max(0, min(1260-334, x-80))
        w = 520 if area == "#systemView" else 334
    pad = 15
    return (x-pad, y-pad, w+2*pad, h+2*pad)


def fit(img, src, box):
    x, y, width, height = box
    pic = ImageOps.contain(src, (width, height), Image.Resampling.LANCZOS)
    img.paste(pic, (x+(width-pic.width)//2, y+(height-pic.height)//2))


def frame(i, area, src=None):
    name, _, words, *_ = scenes[i]
    section = max(k for k, (idx, _) in enumerate(chapters) if i >= idx)
    chapter = chapters[section][1]
    im = Image.new("RGB", (1920, 1080), navy)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 100, 1920, 904), "#e6f0fb")
    label(d, 66, 48, "FestiShield", 48, bold=True)
    label(d, 355, 51, "/   BeyondBug", 32, "#a5caef")
    label(d, 1848, 48, f"{section+1:02}   /   {chapter}", 38, white, True, "rm")
    if name == "intro":
        alpine = Image.open("assets/alpine.webp").convert("RGB")
        im.paste(ImageOps.fit(alpine, (1920,804)), (0,100))
        d.rounded_rectangle((109,232,1194,764), 44, white)
        label(d, 170, 340, "WINTER DESK    /    SAMPLE MESSAGE", 33, "#245a99", True)
        label(d, 170, 487, "Your winter refund", 76, ink, True)
        label(d, 170, 597, "of ₹499 is ready.", 76, ink, True)
        d.rounded_rectangle((1244, 232, 1811, 764), 44, white)
        fit(im, image("sample.png"), (1320, 246, 416, 416))
        label(d, 1528, 695, "₹499  ·  Demo QR", 42, ink, True, "mm")
    elif name == "card" or (area == "#modal" and name != "empty"):
        left = ("AWS local tools", "Lambda + DynamoDB") if name == "health" else ("Family card", "English + Hindi")
        label(d, 120, 376, left[0], 75, ink, True)
        label(d, 120, 480, left[1], 49, "#285d9a")
        label(d, 120, 592, "Winter Hacks   /   BeyondBug", 35, ink)
        if name == "card":
            picture = image("card.png")
        else:
            x, y, w, h = target(name, area)
            picture = image(name+".png").crop((2*x, 2*y, 2*(x+w), 2*(y+h)))
        fit(im, picture, (890,110,975,784))
    else:
        x, y, w, h = area
        picture = image(src or name + ".png")
        w, h = min(w, picture.width/2), min(h, picture.height/2)
        x = max(0, min(x, picture.width/2-w))
        y = max(0, min(y, picture.height/2-h))
        crop = picture.crop((2*x, 2*y, 2*(x+w), 2*(y+h)))
        fit(im, crop, (46,116,1828,772))
    lines = [words]
    if font(48, True).getlength(words) > 1780:
        options = [(words[:j], words[j+1:]) for j, c in enumerate(words) if c == " "]
        lines = min(options, key=lambda pair: max(font(48, True).getlength(v) for v in pair))
    for j, part in enumerate(lines):
        assert font(48, True).getlength(part) < 1840
        label(d, 960, 985+(j-(len(lines)-1)/2)*64, part, 48, white, True, "mm")
    d.rectangle((0,1071,round(1920*(i+1)/len(scenes)),1079), "#74ccff")
    return im


def stamp(seconds):
    sec, ms = divmod(round(seconds*1000), 1000)
    return f"00:{sec//60:02}:{sec%60:02},{ms:03}"


def build(tmp):
    script = tmp / "script.txt"
    def spoken(text):
        return text.replace("₹499", "four hundred and ninety nine rupees").replace("QR", "Q R").replace("AWS", "A W S").replace("CLI", "C L I").replace("DynamoDB", "Dynamo D B").replace("FestiShield", "Festi Shield")
    script.write_text("\n".join(spoken(row[2]) for row in scenes), encoding="utf-8")
    subprocess.run(["piper","-m",str(voice),"-i",str(script),"-d",str(tmp),
                    "--length-scale","1.03"],check=True)
    files = sorted(tmp.glob("*.wav"))
    assert len(files) == len(scenes)
    manifest, subtitles = [], []
    elapsed = 0
    def add(pic, seconds):
        path = tmp / f"shot-{len(manifest)}.jpg"
        pic.save(path, quality=95, subsampling=0)
        manifest.append(f"file '{path}'\nduration {seconds:.6f}\n")
        return path
    with wave.open(str(tmp/"voice.wav"),"wb") as out:
        for i, (row, audio) in enumerate(zip(scenes, files)):
            name, area, caption, *clip = row
            with wave.open(str(audio),"rb") as chunk:
                if not i:
                    out.setparams(chunk.getparams())
                rate = chunk.getframerate()
                samples = chunk.getnframes()
                pause = int(rate*(1.25 if i == len(scenes)-1 else 0.30))
                out.writeframes(chunk.readframes(samples)+bytes(2*pause))
            duration = (samples+pause)/rate
            subtitles.append(f"{i+1}\n{stamp(elapsed)} --> {stamp(elapsed+duration)}\n{caption}\n")
            elapsed += duration
            region = area if area is None or (area == "#modal" and name != "empty") else target(name, area)
            hold = duration
            if i and name == scenes[i-1][0] and area != scenes[i-1][1] and "#modal" not in (scenes[i-1][1], area):
                start = target(name, scenes[i-1][1])
                for step in range(14):
                    t = (step/14)**2 * (3-2*step/14)
                    add(frame(i, tuple(a+(b-a)*t for a,b in zip(start, region))), 0.04)
                hold -= 0.56
            if clip:
                hold -= 0.80
            assert hold > 0
            last = add(frame(i, region), hold)
            if clip:
                for j in range(9):
                    last = add(frame(i, region, clip[0]+str(j)+".jpg"), 0.08 if j<8 else 0.16)
    print(f"{elapsed:.2f} seconds", flush=True)
    assert elapsed < 178, "Shorten narration before export"
    (tmp/"list").write_text("".join(manifest)+f"file '{last}'\n")
    Path("FestiShield.srt").write_text("\n".join(subtitles),encoding="utf-8")
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(tmp/"list"),
        "-i",str(tmp/"voice.wav"),"-vf","fps=25,format=yuv420p","-c:v","libx264","-preset","veryfast",
        "-crf","17","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest","FestiShield.mp4"],check=True)


with tempfile.TemporaryDirectory() as temp:
    build(Path(temp))
