# FestiShield by BeyondBug

## Short writeup

During a winter sale, a shop promises a ₹499 refund. A QR code arrives for the same amount. FestiShield shows that approving the request would send ₹499 to the payee. A family can pause, open the original shopping app and verify the refund independently.

Check two to five related items in one scan, see which details changed, and inspect every warning. The app compares payment direction, amounts and recipients. If there is no unique matching amount, it asks the user to check the items instead of guessing which QR belongs to the refund. It also reads screenshots and QR codes locally, generates English and Hindi advice cards, and offers practice cases and five recovery checklists.

FestiShield combines two compact local models with rules. On 642 held-out multilingual texts, phishing misses fell from 57 to 9 and ordinary messages sent to review fell from 81 to 12. Of 247 phishing examples, 102 reached High risk. One promotion also received High risk. The sample comes from the same dataset as the multilingual training split. That SMS benchmark did not evaluate the QR workflow. See the [evaluation](docs/MULTILINGUAL.md) for limits and sources.

A parcel scam and a holiday sale can reuse a website. With permission, FestiShield remembers a keyed fingerprint for seven days and flags a repeat, without saving messages or raw addresses. A match is a reminder to verify the seller.

The AWS CLI packages the CloudFormation handler and invokes it in AWS’s Lambda Runtime Interface Emulator. Boto3 talks to DynamoDB Local on a private Docker network. The browser can check both services and forget saved destinations. We tested linked messages, real QR decoding, browser isolation and expiry without deploying cloud resources or spending AWS credits.

AI disclosure — OpenAI Codex assisted with research, implementation, tests, documentation and demo production. OpenAI image generation created the illustration. Piper synthesized the narration. See README for dataset, model, font, icon and tool credits.

## Entry checklist — keep separate from the writeup

Consult the [official overview](https://www.wemakedevs.org/aws/winter), [rules updated December 16](https://www.wemakedevs.org/aws/winter/rules) and [conduct policy](https://www.wemakedevs.org/coc).

- Online in India, free, December 17 at 8 AM IST through December 20, 2026. The overview says midnight. Check the form countdown and submit early. No late entries or edits after the deadline.
- Each participant must be 18+, a university student in India, individually registered with WeMakeDevs, checked in for Winter Hacks and verified through AWS Builder Center. General verification can follow submission. Organizers request a profile picture, bio and community introduction. Contact SheerID then contact@wemakedevs.org for verification problems.
- One to four members, cross-campus allowed. One team per person and one entry per team. Tour staff, judges and WeMakeDevs or AWS employees cannot win prizes.
- Original work started within the window only. Preserve genuine Git dates. Credit and license outside material, disclose all AI tools and review every contribution. Follow conduct rules across event channels. Harassment, cheating or abuse can end participation. Report problems privately to organizers. Entrants retain ownership and permit organizer and AWS publicity.
- AWS open source qualifies locally. Start on Free Tier if using cloud and request credits if needed. Judging covers seasonal impact, AWS use, usability, execution and video. Judges only see submitted work. Decisions are final. Scores are private.
- Publish the repository with its original history. Upload the under-three-minute MP4 to YouTube as unlisted or public. Test both links while signed out. Include the short writeup and submit once via Winter Hacks. Verify registered contact details for prize notifications.
- Eight credit prizes total $10,000, with $3,000 for first and $1,000 each for seven others. Amazon interview consideration is separate. Up to ten eligible 2027 or 2028 students may advance. Section 06 requires verification before the event for this path. Check with organizers if verified later. Additional degree, disciplinary, hiring, availability and response-window conditions apply. No interview, employment, relocation or sponsorship guarantee. Terms may change.

## Judge walkthrough

Use [the event criteria](https://www.wemakedevs.org/aws/winter) and [submission rules](https://www.wemakedevs.org/aws/winter/rules) alongside the [2 minute 41 second captioned demo](docs/FestiShield.mp4).

| Criterion | Evidence to check | Remaining limitation |
| --- | --- | --- |
| Seasonal impact | Try the ₹499 winter refund. Inspect both items individually and trace the outgoing payment. | The checker cannot verify a merchant or stop a transaction. |
| AWS use | Open AWS local tools. Save an example destination, reload, detect it in a different offer and forget it. | Lambda emulation and DynamoDB Local leave production permissions and scaling untested. |
| Design and usability | Open the bilingual family card and check that amounts and addresses are absent. Try the narrow mobile view. | Automated layout and accessibility checks need follow-up with real families. |
| Execution | Run the 44 synthetic checks and the separate QR, OCR, isolation and retention tests in README. | The synthetic cases guided tuning. The historical SMS dataset measures spam detection only. |
| Video | The same refund case shows separate verdicts, payment arrows, the live local AWS check, saving and forgetting a returning address and a family card. | The edited walkthrough uses timed browser captures and synthesized speech. The final YouTube link still needs publication. |
