# Tech-lead review: path to a winning Winter Hacks entry

Reviewed on 19 December 2026, about a day before the 20 December 8 AM IST deadline. The review covers architecture, security, DevOps and judging fit. The ratings are one reviewer's estimates against the five published criteria. They are not a prediction.

**What was checked:** the full source tree, CI, compose and CloudFormation files, the 40-test Python suite and `evaluate.py`. The reviewer also ran the detector on 15 realistic Indian scam and legitimate messages.
**What was not checked:** the demo video was not watched, and the Docker plus Playwright stack was not run. The review machine was Windows, and the full stack targets Linux Docker Engine.

---

## Verdict

FestiShield is already above the usual hackathon bar. It has a specific insight (a refund and a QR that go in opposite directions), evidence for its claims, honest limits, a hardened local stack and real CI. The remaining risk is not features. It is **submission mechanics, judge friction and AWS depth**. A strong product still loses if a judge can't run it in five minutes or the AWS story reads as "emulators only".

| Criterion | Now | After this PR | After the checklist below | Why |
|---|:-:|:-:|:-:|---|
| Seasonal impact | 8.5 | 8.5 | 9 | The refund-versus-QR story is memorable and the Hindi/Bengali cards fit the audience. The gap was that common festive scams (digital arrest, bill disconnection) scored too low. |
| AWS use | 6.5 | 6.5 | 8 | Lambda and DynamoDB run only in local emulators. The template contains one function and a role, with no table, logging policy or endpoint. A small real deployment lifts this the most. |
| Usability | 8 | 8 | 8.5 | The phone layout, keyboard use and bilingual advice are strong. The full demo needs Linux, Docker, Tesseract, ZBar and the AWS CLI. |
| Execution | 8.5 | 9 | 9 | Pinned images, `cap_drop`, a read-only filesystem, conditional writes, CI audits and tests. This PR removes a High-risk false positive on real bank OTP texts and makes the tests portable. |
| Video | 7.5 | 7.5 | 8.5 | The 2:51 length fits. `SUBMISSION.md` says the YouTube link "still needs publication". It is unwatched by this reviewer. |
| **Overall** | **7.8** | **8.0** | **8.7** | The last jump depends on the human checklist. This PR cannot do it alone. |

---

## What I verified

| Probe | Before | After this PR |
|---|---|---|
| Genuine bank text: "Your OTP for login is 482910. Do not share it with anyone. - HDFC Bank" | **High risk** | Review carefully |
| "This is CBI officer. Your Aadhaar is linked to money laundering. Stay on video call… transfer funds to safe RBI account" | Review carefully | **High risk** |
| "Customs officer: your parcel has illegal items, you will be arrested unless you pay a fine now" | not checked | **High risk** |
| News sentence "Police arrested two men in the city on Tuesday after a robbery." | Few indicators | Few indicators |
| "Share your OTP with us to get refund" | High risk | High risk |
| `evaluate.py` (44 synthetic scenarios) | 44/44 | 44/44 |
| Unit tests on Windows | 3 failed (path and encoding assumptions) | 39 of 40 pass. The remaining one needs the AWS CLI and Linux, and CI covers it. |

The OTP false positive matters for the demo. A judge who pastes the most common legitimate SMS in India and sees "High risk" will distrust everything else.

---

## Changes in this PR

1. **Detector.** "Do not share it/this code with anyone" is now recognised as safety advice. The "do not share" wording matched the request verb `share`, so the notice scored 6. A new **Authority impersonation** rule needs all four of a claimed official, an arrest or legal threat, direct address ("you") and a payment, call or safe-account instruction. "Digital arrest" and "safe account" also trigger it on their own.
2. **Tests.** Regression tests cover both changes plus negative cases. The suite no longer assumes `/dev/null`, `python3` or a UTF-8 default, so it runs on Windows and macOS.
3. **Windows encoding.** `build.py` and `evaluate.py` read and write UTF-8 explicitly. `₹` and Devanagari characters in the sources broke them under the cp1252 default.
4. **Dependabot.** Weekly updates for GitHub Actions (SHA-pinned), npm, pip and the two compose images.
5. **This review.**

Not changed on purpose: runtime behaviour of the app, compose, CI and the benchmark documents. Rules affect the published held-out numbers, so **re-run `validate_language.py` and update `docs/MULTILINGUAL.md` only if the counts move.** The new rules are narrow and the 44 scenarios are unchanged, but I could not reproduce the held-out set here.

---

## Remaining findings, ranked

### P0 — blocks or weakens the submission

| # | Finding | Action | Owner |
|---|---|---|---|
| 1 | The YouTube link is unpublished (`SUBMISSION.md`). Rules require an unlisted or public upload. | Upload `docs/FestiShield.mp4`, open the link signed out and put it at the top of the README and the form. | Video owner |
| 2 | No `LICENSE` file. The rules and judges expect an open repository. Third-party items already carry CC BY 4.0 and MIT notices. | The team picks a licence (MIT or Apache-2.0 is typical) and adds it. This is a legal choice, so it is not in this PR. | Team lead |
| 3 | Eligibility items are manual: individual registration, check-in, AWS Builder Center and SheerID verification, profile and bio. | One person reads the rules page line by line and ticks each item for each member. | Team lead |
| 4 | Deadline risk: the form countdown and the page's "midnight" wording differ. | Submit at least two hours before 8 AM IST. Don't use the final hour. | Team lead |

### P1 — raises the score

| # | Finding | Action |
|---|---|---|
| 5 | **AWS depth.** `template.yaml` has a role with no policy and one function. There is no log permission, no DynamoDB table and no URL or API. The "AWS use" criterion rewards a real deployment. | Add `AWSLambdaBasicExecutionRole`, a `AWS::DynamoDB::Table` with TTL on `expires`, and a Function URL. Deploy once on the Free Tier, put the URL and a CloudWatch screenshot in the README, then delete the stack. Keep local mode as the default. Run `cfn-lint` (already in CI). |
| 6 | **Judge friction.** Full mode is Linux-only and needs five tools. | Say in the first screen of the README that `python app.py` plus the video is the five-minute path. Consider a GitHub Codespaces or devcontainer config. |
| 7 | **Detector gaps** from the probe set. Lottery ("KBC"), electricity disconnection, work-from-home Telegram jobs, Hindi disconnection threats and Tamil text only reach "Review carefully". Spaced-out text ("C l a i m") scores nothing. | Do not tune further before the deadline. State these in Known limits. Add them to the roadmap. |
| 8 | **Held-out numbers.** 9 of 247 phishing messages get the lowest warning, and training and test share a publisher. The README says so, which is the right call. | Keep the wording. Don't add claims. |

### P2 — hardening, after submission

- `compose.yaml`: add `pids_limit` and `mem_limit` to all services and run `database` as a non-root user. Test each under load first.
- `app.py`: `mimetypes.guess_type()` can return `None` for `.webp` on some Windows setups, which would break the header. Fall back to `application/octet-stream`. A POST without an `Origin` header is allowed. That is acceptable on loopback with a Host check, but document it.
- `ThreadingHTTPServer` has no cap on open connections. The 15-second timeout limits the damage on a local app.
- Add a coverage report and a `make test` or `justfile` entry so contributors have one command.
- Run `gitleaks` in CI. No secrets were found by pattern search, but the README only lists the command.

---

## What to keep (strengths worth protecting)

- The refund-versus-QR comparison is specific and demonstrable in 30 seconds.
- Privacy by design: loopback only, keyed fingerprints, no message storage, a redacted family card.
- Supply chain: SHA-pinned actions, digest-pinned images, `npm audit` and `pip-audit` in CI, `persist-credentials: false`.
- Limits are written down. Judges trust a team that says "nine phishing messages received the lowest warning".

---

## Time plan to the deadline (tech-lead recommendation)

| When | What | Rule |
|---|---|---|
| Now | Merge this PR once CI is green. Add `LICENSE`. | **Feature freeze on behaviour.** Only fixes for demo-breaking bugs. |
| +1 h | Fresh clone on a clean Linux box or VM. Follow the README literally and time it. | Fix docs, not code. |
| +2 h | Upload the video. Check both links signed out. | |
| +3 h | Optional: the real Lambda deployment (finding 5), only if the clone test passed. | Hard stop after two hours. |
| +5 h | Final README pass. Submit the form. | Submit no later than 6 AM IST on the 20th. Earlier is better. |
| After | Screenshot the confirmation. Don't edit after the deadline. | |
