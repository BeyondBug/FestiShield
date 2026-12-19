# FestiShield by BeyondBug

## Short writeup

During winter shopping season, a family expecting several deliveries can easily mistake a fake parcel fee for a genuine update. FestiShield lets people check a message before clicking. It also covers gift vouchers, holiday sales, UPI cashback and urgent charity appeals.

We built a Python scanner and web interface. A small Naive Bayes classifier trained on original synthetic examples works alongside explicit rules. People see the words behind the warning and a way to check independently. Even a routine-looking message cannot establish who sent it.

We use the open-source AWS CLI to package the detector as an inline AWS Lambda function in CloudFormation. Our demo shows the offline build and a local invocation of the extracted handler. The web bridge supports AWS CLI invocation against a local adapter or a private Lambda in Mumbai. We tested the detector and package locally. Playwright verified all six examples in Chromium and tested desktop and mobile layouts. Cloud deployment remains unverified.

AI disclosure — OpenAI Codex assisted with research, code, tests, documentation and video generation. See README for dependency credits.

## Entry checklist — keep separate from the writeup

Consult the [official overview](https://www.wemakedevs.org/aws/winter), [rules updated December 16](https://www.wemakedevs.org/aws/winter/rules) and [conduct policy](https://www.wemakedevs.org/coc).

- Online in India, free, December 17 at 8 AM IST through December 20, 2026. The overview says midnight. Check the form countdown and submit early. No late entries or edits after the deadline.
- Each participant must be 18+, a university student in India, individually registered with WeMakeDevs, checked in for Winter Hacks and verified through AWS Builder Center. General verification can follow submission. Organizers request a profile picture, bio and community introduction. Contact SheerID then contact@wemakedevs.org for verification problems.
- One to four members, cross-campus allowed. One team per person and one entry per team. Tour staff, judges and WeMakeDevs or AWS employees cannot win prizes.
- Original work started within the window only. Preserve genuine Git dates. Credit and license outside material, disclose all AI tools and review every contribution. Follow conduct rules across event channels. Harassment, cheating or abuse can end participation. Report problems privately to organizers. Entrants retain ownership and permit organizer and AWS publicity.
- AWS open source qualifies locally. Start on Free Tier if using cloud and request credits if needed. Judging covers seasonal impact, AWS use, usability, execution and video. Judges only see submitted work. Decisions are final. Scores are private.
- Publish the repository with its original history. Upload the under-three-minute MP4 to YouTube as unlisted or public. Test both links while signed out. Include the short writeup and submit once via Winter Hacks. Verify registered contact details for prize notifications.
- Eight credit prizes total $10,000, with $3,000 for first and $1,000 each for seven others. Amazon interview consideration is separate. Up to ten eligible 2027 or 2028 students may advance. Section 06 requires verification before the event for this path. Check with organizers if verified later. Additional degree, disciplinary, hiring, availability and response-window conditions apply. No interview, employment, relocation or sponsorship guarantee. Terms may change.
