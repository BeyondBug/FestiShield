"""Offline evaluation. Only aggregate counts leave the process."""

import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from detector import scan

DIGESTS = {
    "sms.zip": "1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3",
    "mixed.zip": "9bbf3188fdad81495d8e82825648b9b63b53fc86841a3d26c02629990b233cc3",
    "test.parquet": "2719d61aaf82b4b38e256e7e0d5ecee4a19588a7f522b863c713a435d0dffa31",
    "phishing.csv": "d125c394af792faeb2b71b3f7100cad3b4cece02aff78cb4ec1fb9e7db90f230",
}


def key(text):
    return re.sub(r"\d+", "0", " ".join(text.lower().split()))


def evaluate(rows, excluded, check=scan):
    groups = {}
    stats = Counter()
    conflicts = set()
    languages = defaultdict(Counter)
    for label, text, *language in rows:
        stats["raw"] += 1
        k = key(text)
        if not k or len(text) > 4000:
            stats["invalid"] += 1
        elif k in excluded:
            stats["overlap"] += 1
        elif k in groups:
            stats["repeats"] += 1
            if label != groups[k][0]:
                conflicts.add(k)
        else:
            groups[k] = (label, text, language)
    excluded.update(groups)
    stats["conflicting_groups"] = len(conflicts)
    results = defaultdict(Counter)
    for k, (label, text, language) in groups.items():
        if k not in conflicts:
            verdict = check(text)["level"]
            results[label][verdict] += 1
            if language:
                languages[language[0] + "/" + label][verdict] += 1
            if "upi://pay?" in text.lower():
                stats["upi_uris"] += 1
            stats["tested"] += 1
    report = dict(counts=stats, levels=results)
    if languages:
        report["by_language"] = languages
    return report


def main(folder):
    # Check the packaged Lambda source offline without invoking any AWS services.
    package = json.loads(Path("packaged.json").read_text())
    namespace = {}
    exec(package["Resources"]["Detector"]["Properties"]["Code"]["ZipFile"], namespace)

    def verify(text):
        result = scan(text)
        if namespace["handler"]({"message": text}, None) != result:
            raise ValueError("Packaged result mismatch")
        return result

    for name, digest in DIGESTS.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected dataset version: " + name)
    with zipfile.ZipFile(folder / "sms.zip") as z:
        lines = z.read("SMSSpamCollection").decode().split("\n")
    excluded = {key(line.split("\t", 1)[1]) for line in lines if "\t" in line}
    report = {}
    with zipfile.ZipFile(folder / "mixed.zip") as z:
        data = z.read("Dataset_5971.csv").decode("cp1252", errors="replace")
    rows = csv.DictReader(io.StringIO(data))
    report["Mendeley"] = evaluate(
        ((r["LABEL"].strip().lower(), r["TEXT"]) for r in rows), excluded, verify
    )
    with (folder / "phishing.csv").open(encoding="utf8", newline="") as f:
        rows = csv.reader(f)
        if next(rows)[3] != "message":
            raise ValueError("Unexpected message column")
        report["NCSU"] = evaluate((("phishing", r[3]) for r in rows), excluded, verify)
    import duckdb

    with duckdb.connect() as db:
        rows = db.read_parquet(str(folder / "test.parquet")).project("label, text, source").fetchall()
    report["Bengali test"] = evaluate(rows, excluded, verify)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
