# FestiShield • BeyondBug

A winter scam checker for families in India. A shopper waiting for a Christmas gift receives an unexpected ₹9 redelivery request. FestiShield points out the payment, the deadline and the link, then suggests checking tracking in the original shopping app.

## Try it

From this directory on Linux with Python 3.11+ and AWS CLI v2 on PATH, run

```sh
python3 app.py
```

Open http://127.0.0.1:8080/ and try Parcel, then Routine. Local mode needs no AWS account. Stop with Ctrl+C. The UI requires the server. To run just the detector without AWS CLI, pipe synthetic text into the scanner.

```sh
echo 'Your Christmas parcel is held. Pay ₹9 within 10 minutes at parcel.example' | python3 scan.py
python3 -m unittest -v
```

The tests include a simulated HTTP round trip with a stubbed CLI transport and an actual offline AWS CLI build. For a browser check with the server running, install playwright-core in an isolated directory and run

```sh
deps=$(mktemp -d)
npm install --prefix "$deps" playwright-core
NODE_PATH="$deps/node_modules" CHROMIUM=/usr/bin/chromium node browser.cjs
```

## How a scan works

The browser submits a message of up to 4,000 characters to a loopback Python bridge. The bridge calls AWS CLI lambda invoke. In local mode an unsigned invocation goes to a second loopback endpoint implementing the synchronous Lambda invocation route. This is a small local adapter, not AWS infrastructure. In cloud mode the CLI signs the call and invokes the deployed function in Mumbai. Short, isolated scans suit on-demand AWS Lambda. There is no public function URL or database.

The detector normalizes Unicode, removes formatting characters, then finds payment, urgency, credential, reward, account and link signals. A multinomial Naive Bayes classifier uses smoothed word frequencies from 18 synthetic examples per class. Each recognized word votes once during inference. A scam-like vote contributes two points and a routine vote cannot cancel explicit signs. Six points triggers high risk. Lesser evidence or fewer than two known words prompts review. These are heuristic thresholds. No real-world accuracy has been established.

English is the primary language. Some Hindi phrases work through rules. Misspellings, negation, quoted warnings, unusual domains and unfamiliar languages can cause errors. There is no live URL reputation check, attachment scan or sender authentication. Never rely on a low result to authorize payment.

Use redacted samples. No pasted links are fetched. The bridge prints verdicts, uses temporary files for CLI responses and keeps no application history. Local processes, CLI history if enabled, and browser features can expose content. Cloud mode sends the message to AWS. Keep this demo bound to loopback.

## Optional private AWS deployment

Use an authorized sandbox account, review Free Tier limits and possible charges, and ensure the name festishield is unused. Run from the repository root.

```sh
python3 build.py
aws cloudformation deploy --template-file packaged.json --stack-name festishield-demo --capabilities CAPABILITY_IAM --region ap-south-1
python3 app.py --cloud
```

The build embeds detector.py into a CloudFormation Lambda resource. AWS CLI packages the inline source offline. The placeholder bucket argument is unused. Only deploy packaged.json, never the unfilled template.yaml. Deployment creates a role trusted by Lambda with no data access permissions. The caller needs lambda:InvokeFunction on festishield. Stop the server and remove the stack when done.

```sh
aws cloudformation delete-stack --stack-name festishield-demo --region ap-south-1
```

## Evidence and credits

The CLI tests and packaging ran locally. Chromium passed Playwright checks at 1366 and 390 pixels wide. The Playwright extension verified all six examples through the local AWS CLI bridge. Cloud deployment is untested. Run python3 demo.py with Pillow, FFmpeg with libx264, and Noto Sans installed under /usr/share/fonts/noto to regenerate the silent MP4 from actual CLI output.

Design references include [FTC holiday parcel scams](https://consumer.ftc.gov/consumer-alerts/2024/12/scammers-are-delivering-phishing-messages-holiday-season), [NPCI fraud awareness](https://www.npci.org.in/fraud-awareness) and [India's reporting portal](https://cybercrime.gov.in/). All examples are synthetic. OpenAI Codex assisted with research, implementation, tests, documentation and the demo.

External tools used separately include [AWS CLI](https://github.com/aws/aws-cli) and [Playwright](https://github.com/microsoft/playwright) (Apache 2.0), Python (PSF), Pillow (HPND), FFmpeg (GPL-enabled build with x264), Chromium (BSD and third-party licenses) and Noto Sans (SIL OFL). No tool binaries are vendored.
