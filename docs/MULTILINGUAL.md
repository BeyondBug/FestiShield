# Multilingual SMS evaluation

The detector at 7be775a combines the original UCI model, new Unicode text features and payment rules. Compare it with the previous detector at 7045378. We froze the changes before scoring the validation split. [Counts by language and label](language-validation.json)

| Outcome | Previous | Current |
| --- | ---: | ---: |
| Phishing given High risk | 22 / 247 | 102 / 247 |
| Phishing given Review carefully | 168 / 247 | 136 / 247 |
| Phishing given Few indicators | 57 / 247 | 9 / 247 |
| Ordinary messages given Review carefully | 81 / 238 | 12 / 238 |
| Ordinary messages given High risk | 0 / 238 | 0 / 238 |
| Promotions given Review carefully | 77 / 157 | 61 / 157 |
| Promotions given High risk | 1 / 157 | 1 / 157 |

A warning here includes review or high risk. Phishing warnings rose from 190 to 238. Among the 103 new high-risk verdicts, 102 were labeled phishing. This fraction depends on how common phishing is in the sample. It cannot predict the proportion in someone's inbox.

For Bengali-script messages, ordinary warnings fell from 60 to 1 out of 60. Phishing misses fell from 10 to 1 out of 58. The English subset had one extra ordinary warning (6 of 59). Five Banglish, three English and one Bengali phishing message still received Few indicators.

## Method and limits

We used Shariul Islam's [Bengali SMS Smishing Dataset](https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset), marked MIT by the publisher. From 4,903 training rows, 4,703 remained after normalization, deduplication and exclusion of conflicting labels. The second logistic regression model hashes Unicode words and character trigrams into 16,384 features. It normalizes digit sequences and URL tokens. We quantize weights for offline inference. The original spam model is unchanged.

The prior test split served as development data. For the separate validation run, we excluded normalized matches to all training and previously benchmarked sources and removed duplicates and label conflicts. This left 642 of 701 rows. The validation data comes from the same publisher as the training data. Similar templates can remain. This is a text-only comparison and does not validate real bank identities, payment QR codes, OCR, Hindi performance or handling of unsupported languages.

The multilingual score can add one caution point. A strong vote adds five instead only with an action, a relevant topic such as a bank account or prize, and a payment or link signal. High risk requires six points. A bare link or a model score alone cannot reach it. The app shows Bengali advice for text containing Bengali letters. Family cards remain English and Hindi.

## Rechecking earlier sources

[The earlier 30,778-message run](BENCHMARK.md) is a historical baseline. The repeated run is a development check. On Mendeley, phishing misses fell from 14 to 7 out of 302. Legitimate reviews rose from 42 to 43 out of 735, with zero high warnings. On NC State, misses fell from 273 to 241 and high warnings rose from 620 to 13,331 out of 28,140. That source contains only phishing, so it cannot establish the false-positive rate. The earlier multilingual test split has normalized overlap with training. Use the separate validation results above for the primary comparison.

## Reproduce offline

Use a full trusted Git checkout with the baseline revision. Follow the [dataset file instructions](BENCHMARK.md) and add train.parquet and validation.parquet from the same Hugging Face dataset. Each is the corresponding file under data/. Keep files outside the repository. The weights ship with the application, so these steps are optional.

```sh
python -m pip install -r requirements-train.txt
OPENBLAS_NUM_THREADS=1 python train_multilingual.py /private/data/folder
python build.py
python validate_language.py /private/data/folder > /tmp/validation.json
diff -u docs/language-validation.json /tmp/validation.json
```

Training uses the checked training file only. Validation runs both detectors locally and verifies each new result against the packaged Lambda handler. Dataset messages are never included in the output.
