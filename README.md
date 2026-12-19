# FestiShield · BeyondBug

[Watch the narrated demo](docs/FestiShield.mp4) · [Mobile view](docs/mobile.webp) · [Submission checklist](SUBMISSION.md)

[Multilingual results on 642 held-out messages](docs/MULTILINGUAL.md) · [Previous external benchmark](docs/BENCHMARK.md)

**The message promises you ₹499. The QR asks you to send ₹499.** FestiShield compares related messages, screenshots and UPI requests to show which way money would move. It also checks individual messages and helps families share advice without forwarding the original content.

![The FestiShield text, screenshot and QR scanner](docs/home.webp)

## Run locally

For the web app use Linux, Python 3.11+, AWS CLI v2 on PATH, Tesseract with English data and ZBar (zbarimg). On Arch the image reader packages are tesseract, tesseract-data-eng and zbar. The AWS CLI works in local mode without credentials. For the full version, install Docker Engine and Docker Compose v2 or later on Linux with a host-reachable Docker bridge. Initial setup needs network access for dependencies and images. The scanner needs no AWS account or cloud credits.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python local_stack.py
```

Open [FestiShield](http://127.0.0.1:8080/). Select **Try the ₹499 refund** in Sample inbox. Follow the two arrows, inspect each item and open **Family card** for a bilingual warning that excludes payment details. For a single message, pick Parcel delivery and check the message, then compare Routine text. Try a screenshot, review the extracted text and scan it. Upload a payment QR to read the requested amount and recipient without opening a payment app. Choose Family card on a result to download bilingual advice. Stop the UI with Ctrl+C and stop the local containers with docker compose down. The named volume persists. To try the scanner without Docker, run python app.py instead. The lightweight fallback does not offer private watch.

For a text-only check with the Python standard library, run

```sh
echo 'Parcel held. Pay ₹9 immediately at https://parcel.example' | python3 scan.py
```

Only use redacted examples. Never paste a real password, PIN or OTP.

## Compare a replacement QR

Choose **Check related messages → A replacement QR → Compare items**. Both examples carry the label Winter Market. Compare the UPI addresses and the change from ₹450 to ₹4,500. The warning assumes the requests are for the same purchase. Different purchases can legitimately differ. A missing amount stays unspecified and an invalid request is excluded from the table. The downloadable summary omits the addresses and amounts.

The scanner has no bank lookup. Check the beneficiary in your payment app before paying. See [NPCI guidance on beneficiary name verification](https://www.npci.org.in/uploads/UPI_OC_No_101_A_FY_2025_26_Strengthening_beneficiary_name_verification_and_display_during_UPI_transactions_eb7bd7ed72.pdf).

## Recognize the same destination in a different message

1. Check the Parcel delivery example. Select **Watch for 7 days** beside the unverified website.
2. Reload the page on the same browser and origin. Check **Winter sale at https://parcel.example/other**. This is a reserved example domain. FestiShield never visits it.
3. The new message gets shopping advice and an alert about the previously saved website. This does not establish fraud. Select **Forget** to remove the entry, or **Private watch** to clear all your entries.
4. Open **AWS local tools** to test the emulator and table from the browser.

![Private watch recognizes a repeated site](docs/repeat.webp)

## Local AWS architecture

```mermaid
flowchart LR
    B[Browser] -->|Loopback| P[Python bridge]
    P -->|Images on device| O[Tesseract and ZBar]
    P -->|Unsigned AWS CLI invoke| R
    C[CloudFormation package] -->|Extract handler| R
    subgraph Isolated Docker network
      R[Lambda runtime emulator] -->|Boto3 watch operations| D[(DynamoDB Local)]
      T[Retention worker] -->|Conditional cleanup| D
    end
```

The [AWS Lambda Python image](https://docs.aws.amazon.com/lambda/latest/dg/python-image.html) executes the handler extracted from packaged.json. The [DynamoDB Local image](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html) runs in a private Docker network with no published ports. The bridge discovers the container address at startup. Re-run python local_stack.py after replacing containers or changing detector code. This setup targets Linux Docker Engine, not Docker Desktop networking.

![Live runtime check](docs/runtime.webp)

**Privacy boundaries.** No automatic enrollment. An explicit save creates a random browser-local key. HMAC-SHA256 derives separate scope and destination tokens through Web Crypto. Watch requests carry opaque tokens, never message text. The scan request still contains the text the user chose to inspect. The Lambda emulator uses Boto3 with fixed local test credentials and an explicit internal database endpoint. The table contains a hashed scope, keyed fingerprints, expiry timestamps and a revision token. No raw payee, hostname, screenshot, message or original URL is retained by the watch table. A repeat is exact normalized host or UPI recipient equality. It does not link different domains owned by the same organization.

A browser may save up to 40 entries. Conditional writes prevent simultaneous tabs silently overwriting updates. Expired fingerprints are filtered immediately on read. A worker sweeps the local table on startup and every 15 minutes while running. Stopped volumes retain data until the next cleanup. Clearing site data or changing from localhost to 127.0.0.1 loses access to the old watch. Use Clear private watch first. Browser storage and local Docker access are trusted. No message history is intentionally logged.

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
2. The browser posts up to 4,000 characters to the loopback bridge. The AWS CLI invokes the local handler. One invocation processes either an individual message or the full related set. The database is only needed for watch features.
3. The handler normalizes text and checks payment instructions, access requests, rewards, pressure, links and credential requests. It parses UPI payment fields and displays link hosts without visiting them. A machine learning vote can add two points. Six points triggers high risk. Other clues or limited vocabulary prompt review. Low scores cannot establish safety.
4. A family card uses fixed guidance for the detected category, without the original text, addresses or codes. Copy advice and Listen also use generic guidance. System speech services may process that guidance externally.

![Example family card in English and Hindi](docs/family.webp)

## Model evidence

The second classifier uses Bengali, Banglish, English and mixed-language messages. [Training, source credit, validation and known misses](docs/MULTILINGUAL.md) cover the 4,703 training examples and 642 separately evaluated messages. No model server is needed. Try pasting **আপনার ব্যাংক অ্যাকাউন্ট বন্ধ হবে, এখনই ক্লিক করুন https://bank.example** to see the Bengali warning and compare it with **আপনি কেমন আছেন**.

### Original English spam model

We adapted the [UCI SMS Spam Collection](https://doi.org/10.24432/C5CC84) by T. Almeida and J. Hidalgo (2011), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include normalizing numbers and whitespace, deduplicating normalized messages, a stratified 80/20 split with seed 42, feature hashing and training logistic regression. The derived weights in sms_model.py are distributed under CC BY 4.0. No corpus texts are bundled.

The model hashes words and character trigrams into 16,384 features. Quantized signed-byte weights keep inference small enough for an inline CloudFormation Lambda and require only the Python standard library. We trained on 4,109 texts. Results on 1,028 held-out texts using the quantized classifier are in [metrics.json](metrics.json).

| Actual label | Voted ordinary | Voted spam |
|---|---:|---:|
| Ordinary | 903 | 1 |
| Spam | 15 | 109 |

Spam precision was 99.1% and recall was 87.9%. These figures apply to historical SMS spam classification only. We have no measured accuracy for real festive fraud, combined rules, UPI requests, voice, OCR or Hindi messages. Related templates may occur in both splits. Scores are heuristic, not probabilities. Negation, quoted examples, multilingual text and unfamiliar schemes can mislead the detector. OCR supports English. Some Hindi phrases have rule coverage.

To reproduce, install requirements-train.txt in a separate environment and run python train.py. It downloads the UCI archive, checks its checksum and regenerates the model and metrics. You can pass the archive filename instead.

## Test and rebuild

Run `python evaluate.py` to check 44 synthetic situations across 36 single messages and eight comparisons. The [original cases](scenarios.json) were committed at 58666d9 before adjusting the rules. The baseline missed five of 21 expected high warnings and raised ten extra high warnings on the other 23 cases. The revised handler matches all 44 expectations in both the package and the local AWS runtime. The test combines Review carefully and Few indicators into one group. These cases guided tuning and cannot estimate real-world accuracy.

Run python -m unittest -v for 38 checks including an in-memory HTTP test, a real AWS CLI packaging run and execution of the extracted handler. For browser checks, leave the local server running. Use Node 22.12+, Chromium, qrencode, and a system installation of Noto Sans Regular. Set CHROMIUM if the executable is outside /usr/bin/chromium.

```sh
npm ci
docker compose exec -T retention python - < verify_local.py
REQUIRE_AWS_LOCAL=1 CAPTURE=captures npm test
```

Playwright checks 320, 390, 768 and 1440 pixel layouts, download and clipboard behavior, sample results, dialogs, screenshot extraction and a generated UPI QR. Axe checks ten desktop views including the local health panel and repeated destination. The Docker integration test checks actual conditional writes, browser isolation, schema, expiration, removal and cleanup. Automated checks do not replace user testing.

For the narrated demo install Piper TTS 1.9.2 and FFmpeg with libx264, place [LJ Speech medium](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium) and its adjacent .onnx.json configuration together, then run `node record.cjs captures` to capture the refund interaction followed by python demo.py captures /path/to/en_US-ljspeech-medium.onnx. The walkthrough combines browser captures, local AWS tooling output and synthesized narration.

## Development checks

Pull requests and pushes to main run [.github/workflows/checks.yml](.github/workflows/checks.yml) with read-only repository access. CI checks the npm lockfile and Python runtime dependency, packages the handler and runs local browser workflows. It runs cfn-lint against the template, starts local containers and verifies DynamoDB operations. It has no deployment step. Run these additional checks locally before a release.

```sh
gitleaks git --redact .
npm audit --audit-level=moderate
uvx pip-audit -r requirements.txt
uvx pip-audit -r requirements-train.txt
```

Known-dependency and secret scans are limited to their rules and advisories. They cannot certify that the application is secure. Keep image decoders updated. This loopback server is for local use only.

## Cost and deployment boundary

The illustrated workflow runs on local compute. CloudFormation packaging embeds the source and needs no upload. The bucket argument is an unused CLI placeholder. Local CLI calls run with isolated configuration and no signing. The optional legacy --cloud switch requires a separately deployed, signed scanner and sends reviewed text to AWS. It is outside this setup and has no private watch. Do not enable it for the local demo. There is no cloud deployment or provisioned AWS service in this workflow.

## Research and credits

The recovery checklists draw on the [FTC recovery guide](https://consumer.ftc.gov/articles/what-do-if-you-were-scammed) and the [Indian cybercrime reporting portal](https://cybercrime.gov.in/).

- [FTC holiday package scams](https://consumer.ftc.gov/consumer-alerts/2024/12/scammers-are-delivering-phishing-messages-holiday-season), [charity verification](https://consumer.ftc.gov/consumer-alerts/2026/11/how-avoid-charity-scams-when-donating-giving-tuesday), [NPCI payment guidance](https://www.npci.org.in/fraud-awareness) and [India's cybercrime portal](https://cybercrime.gov.in/). The six UI samples are fictional.
- OpenAI Codex assisted with research, implementation, tests, documentation and demo production. OpenAI image generation created the alpine artwork and earlier fox illustration. Piper generated speech using the LJ Speech model trained on public domain recordings.
- Locally bundled [Lucide icons](https://lucide.dev/) and DM Sans, Fraunces and Noto Sans Devanagari fonts include license notices under assets. System and build tools include AWS CLI, Tesseract, ZBar, Python, Pillow, scikit-learn, NumPy, SciPy, Playwright, axe-core, Chromium, qrencode, Piper, Noto Sans and FFmpeg. Tool binaries are not bundled.

## Simulated user sessions

Three AI agents exercised the app with synthetic inputs. These checks do not measure human usability or real-world detection accuracy.

| Session | Failure reproduced | Repeatable check |
| --- | --- | --- |
| First visit on a phone | The refund shortcut was below the first screen and the Sender label wrapped mid-word. | Open at 320×568 and 390×844. Check the shortcut before scrolling, inspect both arrows and return to a custom scan. |
| Keyboard and privacy | Back followed by Clear left the previous payment in hidden report elements. Edit and Remove lost focus. | Use Tab and Enter to run a check, clear it, edit a comparison and remove an item. Verify focus and inspect the private download. |
| Multilingual shopper | Safety advice could trigger a warning while Hindi or Hinglish QR requests escaped it. | Run the language and linked tests, including a settled refund, a follow-up request and prices written in rupees. |

Overlapping sessions also exposed a local emulator crash. The bridge queues requests for its single emulator. The browser suite starts with four concurrent checks, then simulates image responses arriving in reverse order and tests manual correction and clearing. Separate generated QR images exercise the real decoder. The local queue is intended for a desktop demo. Production throughput has not been evaluated.
