"""Compare the frozen detector and current code without printing any SMS text."""
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from detector import scan
from train_multilingual import read_rows, deduplicate, lang_normalize


def main(folder):
    old = subprocess.check_output([
        "git", "show", "7045378fddacd14d3ea21b95155c96215356bbac:detector.py"
    ])
    baseline = {}
    exec(old, baseline)
    packaged = {}
    code = json.loads(Path("packaged.json").read_text())
    exec(code["Resources"]["Detector"]["Properties"]["Code"]["ZipFile"], packaged)
    seen = {lang_normalize(s) for split in ("train", "test")
            for _, s, _ in read_rows(folder, split)}
    with zipfile.ZipFile(folder / "sms.zip") as z:
        for line in z.read("SMSSpamCollection").decode().splitlines():
            if "\t" in line:
                seen.add(lang_normalize(line.split("\t", 1)[1]))
    with zipfile.ZipFile(folder / "mixed.zip") as z:
        data = z.read("Dataset_5971.csv").decode("cp1252", errors="replace")
        seen.update(lang_normalize(r["TEXT"]) for r in csv.DictReader(io.StringIO(data)))
    with (folder / "phishing.csv").open(encoding="utf8", newline="") as f:
        rows = csv.reader(f)
        next(rows)
        seen.update(lang_normalize(r[3]) for r in rows)
    data = deduplicate(read_rows(folder, "validation"), seen)
    counts = defaultdict(lambda: defaultdict(Counter))
    for label, text, source in data:
        before = baseline["scan"](text)
        after = scan(text)
        if packaged["handler"]({"message": text}, None) != after:
            raise ValueError("Package mismatch")
        for group in ("all", source):
            counts[group][label + "_before"][before["level"]] += 1
            counts[group][label + "_after"][after["level"]] += 1
    print(json.dumps(counts, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
