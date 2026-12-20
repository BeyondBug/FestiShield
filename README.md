# FestiShield

A local scam checker for messages, screenshots and UPI payment codes. Built by **BeyondBug** for Winter Hacks, Bharat Builds Tour.

A winter sale refund promises you ₹499. A second message contains a QR code for exactly ₹499. The amount matches. **The money is going the wrong way.**

- Check the two messages together and see who would pay whom.
- Compare a replacement QR with the original, even if both show the same shop name.
- See which words triggered a warning and what to check before acting.
- Send your family an English and Hindi advice card without forwarding the suspicious message.

[Watch the 2:41 captioned demo](docs/FestiShield.mp4) · [English subtitles](docs/FestiShield.srt) · [Take the five-minute tour](#a-five-minute-tour) · [Check the evidence](#whats-built) · [Read the limits](#known-limits)

![Two arrows show the promised ₹499 coming to you and the actual UPI request sending ₹499 to the payee](docs/linked.webp)

---

## Quick start

**Try the refund without Docker or an AWS account.** From the repository root, run `python3 app.py --lite` with Python 3.11 or newer. On Windows use `py app.py --lite`. Open [the local scanner](http://127.0.0.1:8080/) and choose **Try the ₹499 refund**. This mode runs the same detector and comparison logic using the standard library. Paste text or a decoded UPI request. Image reading and private watch are off. Stop it with Ctrl+C before starting the full app.

For the full app, use Linux with Python 3.11+, AWS CLI v2, Docker Engine with Compose v2, Tesseract with English data and ZBar (`zbarimg`). The host must be able to reach the Docker bridge. On Arch, the image packages are `tesseract`, `tesseract-data-eng` and `zbar`.

From the repository root, run

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python local_stack.py
```

Open **[FestiShield on port 8080](http://127.0.0.1:8080/)** and select **Try the ₹499 refund**. No account, AWS credentials or cloud credits are needed. The first run downloads dependencies and container images.

| What you want to try | How to start | What runs |
|---|---|---|
| Full demo | `python local_stack.py` | Browser app, Lambda emulator, DynamoDB Local and cleanup worker |
| Browser without Docker | `python app.py` | Local scanner and image tools without private watch |
| One message in a terminal | `python3 scan.py` | Python standard library and the bundled models, reading from standard input |

Choose one browser mode at a time. To stop it, press Ctrl+C. After the full demo, run `docker compose down` to stop the containers. The named volume persists across restarts.

### Three examples to try

| Example | Where to find it | What to look for |
|---|---|---|
| A winter refund | **Try the ₹499 refund** | Neither item reaches High risk alone. The pair does. |
| A replacement QR | **Check related messages → A replacement QR** | The label stays Winter Market while the payee changes and ₹450 becomes ₹4,500. |
| A routine delivery | **Sample inbox → Routine text** | An expected order update has few warning signs. |

For a quick terminal check, try a fictional parcel fee.

```bash
echo 'Parcel held. Pay ₹9 immediately at https://parcel.example' | python3 scan.py
```

Use redacted examples. Never paste a real password, PIN or OTP.

---

## A five-minute tour

**First minute · Follow the money**

1. Open **Try the ₹499 refund** and follow the two arrows.
2. Expand each item to see its individual verdict. The first promises money coming in. Approving the second would send money out.
3. Open **Family card** to preview the warning. **Save private summary** produces a separate text file without the original messages, amounts or addresses.

**Second minute · Compare two codes**

1. Select **Edit items**, then **Clear all**. Choose **A replacement QR** and **Compare items**.
2. Compare the UPI addresses and amounts. A QR label cannot verify a bank recipient.
3. Try the same comparison with two fictional QR images using **Read QR**. Check the decoded values before comparing.

**Third minute · Find a returning destination**

1. Return to **Single check**. Select **Parcel delivery**, run the check and choose **Watch for 7 days**.
2. Reload the same browser tab. Paste `Winter sale at https://parcel.example/other` and run another check.
3. The shopping offer points to the same host as the parcel message. Choose **Forget**, then open **AWS local tools** to check the emulator and database.

**Fourth minute · Change the language**

1. Paste `আপনার ব্যাংক অ্যাকাউন্ট বন্ধ হবে, এখনই ক্লিক করুন https://bank.example` and check the warning in Bengali.
2. Select **New check** and try `আপনি কেমন আছেন` (“How are you?”).
3. Compare the explanations. A message written in Bengali no longer gets a warning simply because the English model lacks vocabulary.

**Fifth minute · Practise a decision**

1. Open **Practice** and work through six short decisions. Each answer includes an explanation.
2. Open **Get help** to see what to do after sharing a code or sending money. Closing the dialog clears the checklist. FestiShield does not file a report.

## Running Outcomes

The following captures come from the running app. [See the phone layout](docs/mobile.webp).

<table>
<tr>
<td width="50%" valign="top"><img src="docs/home.webp" alt="Scanner with message, screenshot and QR tabs beside six sample messages"><br><b>Sample inbox.</b> Start with a fictional message and change any detail.</td>
<td width="50%" valign="top"><img src="docs/report.webp" alt="Parcel report with highlighted text and an unverified website"><br><b>Parcel fee.</b> Read the clues and inspect the host without visiting it.</td>
</tr>
<tr>
<td valign="top"><img src="docs/screenshots/replacement.png" alt="Payment table highlighting a new address and the increase from ₹450 to ₹4,500"><br><b>Replacement QR.</b> See exactly which payment fields changed.</td>
<td valign="top"><img src="docs/repeat.webp" alt="A shopping offer matches a previously saved destination"><br><b>Private watch.</b> Spot the same destination in a different story.</td>
</tr>
<tr>
<td valign="top"><img src="docs/screenshots/bengali.png" alt="An account warning with the next action in Bengali"><br><b>Bengali advice.</b> Read the next step in the language of the message.</td>
<td valign="top"><img src="docs/screenshots/refundCard.png" alt="English and Hindi refund warning ready to save as a PNG"><br><b>Family card.</b> Share advice without passing along the payment code.</td>
</tr>
<tr>
<td valign="top"><img src="docs/screenshots/practice.png" alt="A practice question with several possible responses"><br><b>Practice.</b> Choose what to do before seeing the explanation.</td>
<td valign="top"><img src="docs/runtime.webp" alt="Local Lambda and DynamoDB status in the AWS tools dialog"><br><b>AWS local tools.</b> Check the services powering the demo.</td>
</tr>
</table>

---

## What's built

### Message and payment checks

| Feature | Where it works | Proof |
|---|---|---|
| Text, screenshot and QR input | [Image decoding](extract.py) and [browser editor](assets/app.js) | [Generated QR and OCR tests](browser.cjs) |
| Payment direction | [Related checks](linked.py) compare two to five items in one invocation | [Refund and repeat cases](test_linked.py) |
| Changed recipient or price | [Comparison table](assets/compare.js) shows differing fields | [Replacement and equivalent amounts](test_payment_changes.py) |
| Multilingual warnings | [Detector](detector.py) combines two models with rules | [Bengali checks](test_multilingual.py) and [Hindi and Hinglish checks](test_language.py) |

### Privacy and local AWS

| Feature | Where it works | Proof |
|---|---|---|
| Private watch | [Browser fingerprints](assets/watch.js) and [local table operations](watch.py) | [Isolation, expiry and deletion](verify_local.py) |
| Local Lambda execution | [Build](build.py), [bridge](app.py) and [Docker services](compose.yaml) | [Concurrent scans](concurrent.cjs) |
| Clearing and editing | [Single checks](assets/app.js) and [comparison editor](assets/compare.js) | [Keyboard focus and overlapping image reads](interaction.cjs) |
| Family sharing and practice | [Result actions](assets/app.js) | [Download, redaction and practice checks](browser.cjs) |

---

## How a check works

1. Tesseract reads screenshots and ZBar decodes QR codes locally. PNG, JPEG and WebP images can be up to 6 MB and 12 megapixels. Correct the extracted text before submitting.
2. The browser sends up to 4,000 characters in total to the loopback server. The AWS CLI invokes the packaged handler once for the whole check.
3. The handler checks for credential requests, suspicious payments, time pressure and other clues. It parses payment fields and link hosts without visiting the destinations.
4. For related items, the result takes the highest individual or comparison warning. The direction diagram requires one matching amount between a pending credit and a valid request, without a conflicting address or recognized unrelated payment note. When several pairs fit, or none does, the app asks you to check the items. A matching price alone cannot establish that two messages are related.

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

The [AWS Lambda Python image](https://docs.aws.amazon.com/lambda/latest/dg/python-image.html) executes the handler extracted from `packaged.json`. The [DynamoDB Local image](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html) runs in a private Docker network with no published ports. The bridge discovers the container address at startup. Re-run `python local_stack.py` after replacing containers or changing detector code. This setup targets Linux Docker Engine, not Docker Desktop networking.

## How well does it work?

We compared the previous detector with the multilingual version on the same 642 held-out messages. [See the filtering method and language breakdown](docs/MULTILINGUAL.md).

| Outcome | Previous | Current |
|---|---:|---:|
| Phishing given High risk | 22 / 247 | 102 / 247 |
| Phishing given Review carefully | 168 / 247 | 136 / 247 |
| Phishing given Few indicators | 57 / 247 | 9 / 247 |
| Ordinary messages sent to review | 81 / 238 | 12 / 238 |
| Ordinary messages given High risk | 0 / 238 | 0 / 238 |
| Promotions given High risk | 1 / 157 | 1 / 157 |

**Nine phishing messages received the lowest warning.** The training and validation splits come from the same publisher. Similar wording can occur across splits. These figures do not establish performance on live festive fraud or UPI transactions.

The multilingual model learned from 4,703 messages. A strong model vote needs supporting evidence such as an action, a relevant financial topic and a link or payment route to produce the strongest warning. The [earlier evaluation](docs/BENCHMARK.md) covers 30,778 messages from three sources.

<details>
<summary>Original English spam model and training instructions</summary>

We adapted the [UCI SMS Spam Collection](https://doi.org/10.24432/C5CC84) by T. Almeida and J. Hidalgo (2011), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include normalizing numbers and whitespace, deduplicating normalized messages, a stratified 80/20 split with seed 42, feature hashing and training logistic regression. The derived weights in sms_model.py are distributed under CC BY 4.0. No corpus texts are bundled.

The model hashes words and character trigrams into 16,384 features. Quantized signed-byte weights keep inference small enough for an inline CloudFormation Lambda and require only the Python standard library. We trained on 4,109 texts. Results on 1,028 held-out texts using the quantized classifier are in [metrics.json](metrics.json).

| Actual label | Voted ordinary | Voted spam |
|---|---:|---:|
| Ordinary | 903 | 1 |
| Spam | 15 | 109 |

Spam precision was 99.1% and recall was 87.9%. These figures apply to historical SMS spam classification only. The split does not test UPI payments, OCR, voice or Hindi messages. Related templates may occur in both splits. Scores are heuristic, not probabilities. Negation, quoted examples, multilingual text and unfamiliar schemes can mislead the detector. OCR supports English. Some Hindi phrases have rule coverage.

To retrain, install `requirements-train.txt` in a separate environment and run `python train.py`. The script verifies the UCI download and rebuilds the weights and metrics. Pass the archive path as an argument to reuse a local copy.

</details>

## Security and privacy

- **Before scanning**, use **Mask details** to replace common email addresses, long numbers and labelled codes. Check the remaining text yourself. The original message stays visible in the evidence panel until cleared.
- **When sharing**, the family card and text summary omit message content and payment details. Listen uses generic advice, which the system speech service may process. Clearing the app cannot recall a download or clipboard copy.
- **When saving a destination**, the browser creates a local key and derives separate scope and destination tokens with HMAC-SHA256. DynamoDB Local stores fingerprints, an expiry and revision metadata. The scan itself still receives the text you chose to inspect.
- **When removing a destination**, choose **Forget** or **Clear private watch** before clearing browser data or switching between localhost and 127.0.0.1. A different browser origin cannot manage the old entries.

A browser can save up to 40 destinations. Conditional writes protect simultaneous edits. Expired entries disappear from reads immediately. The cleanup worker runs on startup and every 15 minutes. A stopped volume retains records until cleanup resumes. The local browser profile and Docker host are trusted.

---

## Development

Run the Python checks from the project root. The models are bundled and do not need retraining.

```bash
python -m unittest -v
python evaluate.py
```

The 49 unit tests include an HTTP check, packaging with the AWS CLI and execution of the extracted handler. The [44 synthetic scenarios](scenarios.json) helped tune the rules. The baseline missed five expected high warnings and raised ten extra ones. Case 38 now expects review because the refund has no stated amount. The earlier baseline used the original label. [Refund tests](test_refund_flow.py) cover receipts, future credits, shared safety advice and competing QR requests.

### Browser and database checks

Leave the full app running. Use Node 22.12+, Chromium, qrencode and Noto Sans Regular. Set `CHROMIUM` if your browser is outside `/usr/bin/chromium`.

```bash
npm ci
docker compose exec -T retention python - < verify_local.py
REQUIRE_AWS_LOCAL=1 CAPTURE=captures npm test
```

Playwright checks four widths from 320 to 1440 pixels. It tests concurrent scans, out-of-order image reads, keyboard navigation, generated payment QRs, OCR and downloads. Axe checks ten desktop views. [GitHub Actions](.github/workflows/checks.yml) runs the suite without deploying to AWS.

<details>
<summary>Simulated user sessions and regression checks</summary>

Three AI agents exercised the app with synthetic inputs. These checks do not measure human usability or real-world detection accuracy.

| Session | Failure reproduced | Repeatable check |
| --- | --- | --- |
| First visit on a phone | The refund shortcut was below the first screen and the Sender label wrapped mid-word. | Open at 320×568 and 390×844. Check the shortcut before scrolling, inspect both arrows and return to a custom scan. |
| Keyboard and privacy | Back followed by Clear left the previous payment in hidden report elements. Edit and Remove lost focus. | Use Tab and Enter to run a check, clear it, edit a comparison and remove an item. Verify focus and inspect the private download. |
| Multilingual shopper | Safety advice could trigger a warning while Hindi or Hinglish QR requests escaped it. | Run the language and linked tests, including a settled refund, a follow-up request and prices written in rupees. |

Overlapping sessions also exposed a local emulator crash. The bridge queues requests for its single emulator. The browser suite starts with four concurrent checks, then simulates image responses arriving in reverse order and tests manual correction and clearing. Separate generated QR images exercise the real decoder. The local queue is intended for a desktop demo. Production throughput has not been evaluated.

</details>

<details>
<summary>Dependency and secret checks</summary>

```bash
gitleaks git --redact .
npm audit --audit-level=moderate
uvx pip-audit -r requirements.txt
uvx pip-audit -r requirements-train.txt
```

These checks cover known advisories and configured rules. Keep image decoders updated.

</details>

<details>
<summary>Rebuild the narrated demo</summary>

Install Piper TTS 1.9.2 and FFmpeg with libx264. Place the [LJ Speech medium voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium) and its adjacent configuration together. With the full local stack running, record the demo in a fresh browser profile. These commands write FestiShield.mp4 with visible captions and FestiShield.srt in the project root.

```bash
node record.cjs captures
python demo.py captures /path/to/en_US-ljspeech-medium.onnx
```

</details>

---

## Known limits

- A low warning cannot authenticate a sender. FestiShield cannot verify a bank beneficiary, block a transaction or recover money. See [NPCI guidance on beneficiary names](https://www.npci.org.in/uploads/UPI_OC_No_101_A_FY_2025_26_Strengthening_beneficiary_name_verification_and_display_during_UPI_transactions_eb7bd7ed72.pdf).
- Compare items from the same purchase. Fees, multiple prices, unfamiliar UPI handles and legitimate changes can mislead the comparison. A repeated host can belong to a genuine service.
- OCR reads English. The detector covers selected Hindi and Hinglish phrases, and the second model covers Bengali, Banglish, English and mixed messages. Family cards are in English and Hindi.
- The local server is for one machine. Invocations queue behind a single emulator. Production traffic and cloud permissions have not been tested.
- The default setup uses unsigned local calls. The separate `--cloud` mode sends reviewed text to a deployed AWS scanner, requires credentials and may incur charges. It has no private watch. Leave it off for this demo.

---

## Where things are

```text
index.html, assets/       Browser interface, watch controls and family cards
app.py, extract.py        Loopback server, screenshot reading and QR decoding
detector.py, linked.py    Single-message rules and comparisons
sms_model.py              Original English SMS classifier
multilingual.py           Unicode features for the second classifier
language_weights.py       Bundled multilingual weights
local_stack.py, build.py  Local startup and CloudFormation packaging
watch.py, local_db.py     Watch operations, storage and retention
docs/                     Demo, screenshots and evaluation reports
```

| Document | What's in it |
|---|---|
| [Two-person observation sheet](docs/OBSERVATION.md) | Uncoached first-use task and blank recording sheet |
| [Submission checklist](SUBMISSION.md) | Winter Hacks writeup, eligibility and judging walkthrough |
| [Multilingual evaluation](docs/MULTILINGUAL.md) | Training, holdout filtering, errors and reproduction steps |
| [External SMS benchmark](docs/BENCHMARK.md) | Earlier dataset results and limitations |
| [Validation counts](docs/language-validation.json) | Before and after results by language and label |
| [English classifier metrics](metrics.json) | Original held-out spam classification results |

## Credits and licenses

The multilingual weights use [Shariul Islam’s Bengali SMS Smishing Dataset](https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset), marked MIT by its publisher. The English model uses the UCI collection credited above.

The recovery checklists draw on the [FTC recovery guide](https://consumer.ftc.gov/articles/what-do-if-you-were-scammed) and the [Indian cybercrime reporting portal](https://cybercrime.gov.in/).

- [FTC holiday package scams](https://consumer.ftc.gov/consumer-alerts/2024/12/scammers-are-delivering-phishing-messages-holiday-season), [charity verification](https://consumer.ftc.gov/consumer-alerts/2026/11/how-avoid-charity-scams-when-donating-giving-tuesday), [NPCI payment guidance](https://www.npci.org.in/fraud-awareness) and [India's cybercrime portal](https://cybercrime.gov.in/). The six UI samples are fictional.
- OpenAI Codex assisted with research, implementation, tests, documentation and demo production. OpenAI image generation created the alpine artwork and earlier fox illustration. Piper generated speech using the LJ Speech model trained on public domain recordings.
- Locally bundled [Lucide icons](https://lucide.dev/) and DM Sans, Fraunces and Noto Sans Devanagari fonts include license notices under assets. System and build tools include AWS CLI, Tesseract, ZBar, Python, Pillow, scikit-learn, NumPy, SciPy, Playwright, axe-core, Chromium, qrencode, Piper, Noto Sans and FFmpeg. Tool binaries are not bundled.
