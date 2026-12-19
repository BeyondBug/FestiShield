# How often does FestiShield warn?

Detector revision 99b3cbc. We tested 30,778 distinct normalized SMS groups from 75,401 rows. A second run reproduced the counts and checked every result against the packaged Lambda handler offline. We did not retrain or change thresholds. [Machine-readable counts by language](benchmark.json)

| Source and label | Tested | Few indicators | Review carefully | High risk | Review or high |
| --- | ---: | ---: | ---: | ---: | ---: |
| NC State phishing | 28,140 | 273 | 27,247 | 620 | 99.03% |
| Mendeley smishing | 302 | 14 | 237 | 51 | 95.36% |
| Mendeley spam | 214 | 29 | 178 | 7 | 86.45% |
| Mendeley legitimate | 735 | 693 | 42 | 0 | 5.71% |
| Multilingual smishing | 552 | 113 | 407 | 32 | 79.53% |
| Multilingual normal | 495 | 322 | 173 | 0 | 34.95% |
| Multilingual promotional | 340 | 140 | 199 | 1 | 58.82% |

## What failed

Of 28,994 phishing examples, 400 got the lowest warning and only 703 reached High risk. An unverified link or limited vocabulary can trigger Review carefully. Counting every review as a successful fraud identification would overstate performance. NC State contains positives only and dominates the sample. Use per-source counts instead of an overall accuracy score.

All 128 ordinary Bengali-script messages received Review carefully. Of 138 Bengali phishing messages, 117 received Review carefully and 21 received Few indicators. None reached High risk. In Banglish, 42 of 140 phishing messages received Few indicators. Evaluate language coverage and the burden of unnecessary warnings before extending claims to these audiences.

No tested row contained a literal UPI payment URI. These results cannot measure payment comparisons, QR decoding, modern Indian fraud prevalence or real user decisions. Future tuning needs a fresh independent evaluation.

## Data and filtering

Download into a private folder outside Git. Keep messages offline and never visit embedded links. Only counts are published. The script checks input hashes. No dataset code is executed.

1. Save the [UCI SMS Spam Collection](https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip) by Almeida and Hidalgo as sms.zip. The entire collection including the holdout is excluded. CC BY 4.0.
2. Download all files from [Mishra and Soni, Mendeley Data v1](https://doi.org/10.17632/f45bkkt8pr.1), CC BY 4.0. Save the inner Dataset_5971.zip as mixed.zip. Read the CSV as Windows-1252 with replacement for undefined bytes. 4,605 rows matched UCI after normalization. Seven groups with conflicting labels were excluded.
3. Save phishing_messages.csv from [Nahapetyan et al., On SMS Phishing Tactics and Infrastructure, IEEE S&P 2024](https://github.com/wspr-ncsu/sms-phishing) as phishing.csv. MIT repository. Only the fourth field is scored. The header has six columns and data rows have seven.
4. Save data/test-00000-of-00001.parquet from [Shariul Islam's Bengali SMS Smishing Dataset](https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset) as test.parquet. Dataset card lists MIT. Only the published test split is used.

Following train.py, lowercase text, collapse whitespace and replace each digit run with a zero for matching only. Process sources in the order above. Exclude earlier matches and keep the first original text per key within each source unless labels conflict. This can merge distinct amounts and miss paraphrases or related campaigns. The labels come from the publishers and have not been independently adjudicated.

## Reproduce

Use the trusted project checkout and local AWS CLI. DuckDB is only needed to read the test snapshot. Run from the repository root after installing dependencies.

```sh
python3 build.py
uv run --with duckdb==2.0.1 python benchmark.py /private/data/folder > /tmp/results.json
diff -u docs/benchmark.json /tmp/results.json
```
