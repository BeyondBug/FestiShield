# FestiShield · BeyondBug

[Watch the narrated demo](docs/FestiShield.mp4) · [Mobile view](docs/mobile.webp) · [Submission checklist](SUBMISSION.md)

**The message promises you ₹499. The QR asks you to send ₹499.** FestiShield compares related messages, screenshots and UPI requests to show which way money would move. It also checks individual messages and helps families share advice without forwarding the original content.

![The FestiShield text, screenshot and QR scanner](docs/home.webp)

## Run locally

For the web app use Linux, Python 3.11+, AWS CLI v2 on PATH, Tesseract with English data and ZBar (zbarimg). On Arch the image reader packages are tesseract, tesseract-data-eng and zbar. The AWS CLI works in local mode without credentials. If you already have Pillow installed, you can run python3 app.py directly.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open [FestiShield](http://127.0.0.1:8080/). Pick Parcel delivery and check the message, then compare Routine text. Try a screenshot, review the extracted text and scan it. Upload a payment QR to read the requested amount and recipient without opening a payment app. Choose Family card on a result to download bilingual advice. Stop the server with Ctrl+C.

For a text-only check with the Python standard library, run

```sh
echo 'Parcel held. Pay ₹9 immediately at https://parcel.example' | python3 scan.py
```

Only use redacted examples. Never paste a real password, PIN or OTP.

## Try a linked check

Choose **Check related messages → A winter refund → Compare items**. The offer alone returns Few indicators. The QR alone returns Review carefully. Together they produce High risk because a promised credit conflicts with an outgoing payment. Expand each item for its original explanation. Try the changed-price example next.

![A refund promise and a request to send money](docs/linked.webp)

- Compare two to five related items in one AWS CLI invocation, with up to 4,000 characters total. Each screenshot or QR is decoded locally first. In cloud mode the reviewed text of all items goes to Lambda.
- The combined verdict is the highest individual or comparison warning. Shared exact hosts or UPI addresses, different recipients and conflicting single rupee amounts prompt review. Reuse is not proof of common ownership. Only combine items from the same situation.
- The direction diagram shows the first recognized refund and first valid payment request. There may be other references. Multiple prices, fees, legitimate refunds, unfamiliar handles and payment requests mixed into prose may be misinterpreted. Comparison uses rules, not a trained fraud probability.
- Save a plain-text summary of risk levels and fixed advice without original text, amounts or addresses. It is not evidence for a police report. Keep originals separately. Clear all resets the workspace. Downloaded files remain on your device.
- **Get help** offers five local checklists based on what happened. Closing the dialog clears the checks. No report is filed automatically.

## Explore the scanner

- **Sample inbox** loads one of six fictional messages into the editor. Edit any detail before checking.
- **Mask details** replaces common email addresses, long numbers and some labelled codes locally. Review the result before sending. It can miss private information and change the meaning of a message.
- **Link review** shows unvisited host names for explicit HTTP, HTTPS and www links. It separates user information before @ from the host and omits paths and query values in the host panel. The original message is still shown in the evidence panel.
- **Practice** lets you make six decisions about winter sales, parcels, cashback and other requests. Explanations and scores stay in the current tab.
- **New check** clears the current message and result. It cannot remove text already copied or files already downloaded.

![Parcel evidence and destination details](docs/report.webp)

## What happens during a check

1. Local Tesseract or ZBar reads a PNG, JPEG or WebP up to 6 MB and 12 MP. The user can correct OCR errors. Only the reviewed text is passed to the detector.
2. The browser posts up to 4,000 characters to a loopback Python bridge. The bridge runs AWS CLI lambda invoke. In local mode the CLI sends an unsigned request to our loopback adapter implementing the synchronous Lambda invocation route. In cloud mode it signs the call to the deployed Lambda in Mumbai. Short independent scans fit on-demand Lambda. No public endpoint, database or paid model API is required.
3. The handler normalizes text and checks payment instructions, access requests, rewards, pressure, links and credential requests. It parses UPI payment fields and displays link hosts without visiting them. A machine learning vote can add two points. Six points triggers high risk. Other clues or limited vocabulary prompt review. Low scores cannot establish safety.
4. A family card uses fixed guidance for the detected category, without the original text, addresses or codes. Copy advice and Listen also use generic guidance. System speech services may process that guidance externally.

![Example family card in English and Hindi](docs/family.webp)

## Model evidence

We adapted the [UCI SMS Spam Collection](https://doi.org/10.24432/C5CC84) by T. Almeida and J. Hidalgo (2011), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include normalizing numbers and whitespace, deduplicating normalized messages, a stratified 80/20 split with seed 42, feature hashing and training logistic regression. The derived weights in sms_model.py are distributed under CC BY 4.0. No corpus texts are bundled.

The model hashes words and character trigrams into 16,384 features. Quantized signed-byte weights keep inference small enough for an inline CloudFormation Lambda and require only the Python standard library. We trained on 4,109 texts. Results on 1,028 held-out texts using the quantized classifier are in [metrics.json](metrics.json).

| Actual label | Voted ordinary | Voted spam |
|---|---:|---:|
| Ordinary | 903 | 1 |
| Spam | 15 | 109 |

Spam precision was 99.1% and recall was 87.9%. These figures apply to historical SMS spam classification only. We have no measured accuracy for real festive fraud, combined rules, UPI requests, voice, OCR or Hindi messages. Related templates may occur in both splits. Scores are heuristic, not probabilities. Negation, quoted examples, multilingual text and unfamiliar schemes can mislead the detector. OCR supports English. Some Hindi phrases have rule coverage.

To reproduce, install requirements-train.txt in a separate environment and run python train.py. It downloads the UCI archive, checks its checksum and regenerates the model and metrics. You can pass the archive filename instead.

## Test and rebuild

Run python -m unittest -v for 20 checks including an in-memory HTTP test, a real AWS CLI packaging run and execution of the extracted handler. For browser checks, leave the local server running. Use Node 22.12+, Chromium, qrencode, and a system installation of Noto Sans Regular. Set CHROMIUM if the executable is outside /usr/bin/chromium.

```sh
npm ci
CAPTURE=captures npm test
```

Playwright checks 320, 390, 768 and 1440 pixel layouts, download and clipboard behavior, sample results, dialogs, screenshot extraction and a generated UPI QR. Axe checks the home, parcel, linked editor, combined results and help views at desktop width. Automated checks do not replace user testing.

For the narrated demo install Piper TTS 1.9.2 and FFmpeg with libx264, place [LJ Speech medium](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium) and its adjacent .onnx.json configuration together, then run python demo.py captures /path/to/en_US-ljspeech-medium.onnx. The walkthrough combines browser captures, local AWS tooling output and synthesized narration.

## Development checks

Pull requests and pushes to main run [.github/workflows/checks.yml](.github/workflows/checks.yml) with read-only repository access. CI checks the npm lockfile and Python runtime dependency, packages the handler and runs local browser workflows. It has no deployment step. Run these additional checks locally before a release.

```sh
gitleaks git --redact .
npm audit --audit-level=moderate
uvx pip-audit -r requirements.txt
uvx pip-audit -r requirements-train.txt
```

Known-dependency and secret scans are limited to their rules and advisories. They cannot certify that the application is secure. Keep image decoders updated. This loopback server is for local use only.

## Optional private AWS deployment

Cloud deployment was not performed. Check costs, Free Tier eligibility and that the function name festishield is unused in your authorized account. From the project root run

```sh
python3 build.py
aws cloudformation deploy --template-file packaged.json --stack-name festishield-demo --capabilities CAPABILITY_IAM --region ap-south-1
python3 app.py --cloud
```

The build embeds features, model and detector into the Lambda resource. AWS CLI packages this inline source offline, so the required bucket argument is a placeholder. Only deploy packaged.json. The stack creates a Lambda execution role with no data access grants. The caller needs lambda:InvokeFunction on festishield. Stop the bridge and remove the stack after use.

```sh
aws cloudformation delete-stack --stack-name festishield-demo --region ap-south-1
```

Keep the demo bound to loopback. The bridge uses temporary files for CLI responses, omits verdicts from its logs and has no scan database. Local mode runs the AWS CLI with an isolated configuration. Browser features, local processes and CLI history if enabled can expose data. In cloud mode checked text leaves the device. The demo does not verify sender identity, query reputation databases or authenticate displayed payees.

## Research and credits

The recovery checklists draw on the [FTC recovery guide](https://consumer.ftc.gov/articles/what-do-if-you-were-scammed) and the [Indian cybercrime reporting portal](https://cybercrime.gov.in/).

- [FTC holiday package scams](https://consumer.ftc.gov/consumer-alerts/2024/12/scammers-are-delivering-phishing-messages-holiday-season), [charity verification](https://consumer.ftc.gov/consumer-alerts/2026/11/how-avoid-charity-scams-when-donating-giving-tuesday), [NPCI payment guidance](https://www.npci.org.in/fraud-awareness) and [India's cybercrime portal](https://cybercrime.gov.in/). The six UI samples are fictional.
- OpenAI Codex assisted with research, implementation, tests, documentation and demo production. OpenAI image generation created the alpine artwork and earlier fox illustration. Piper generated speech using the LJ Speech model trained on public domain recordings.
- Locally bundled [Lucide icons](https://lucide.dev/) and DM Sans, Fraunces and Noto Sans Devanagari fonts include license notices under assets. System and build tools include AWS CLI, Tesseract, ZBar, Python, Pillow, scikit-learn, NumPy, SciPy, Playwright, axe-core, Chromium, qrencode, Piper, Noto Sans and FFmpeg. Tool binaries are not bundled.
