"""Rebuild the SMS weights offline. Only the published training split is fitted."""
import base64
import hashlib
from pathlib import Path
import sys
import zlib

import duckdb
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from multilingual import LANG_DIM, lang_features, lang_normalize


def read_rows(folder, split):
    checksums = {
        "train": "9fb92ea7e185297f4dd66442a7ed5f11ffc82d501c1ca2ea38385f430b9fe18e",
        "validation": "a6a652087bbc328618cc39720a3ec66be53e106d9184dcf83791bc4da705a1fc",
        "test": "2719d61aaf82b4b38e256e7e0d5ecee4a19588a7f522b863c713a435d0dffa31",
    }
    file = folder / (split + ".parquet")
    if hashlib.sha256(file.read_bytes()).hexdigest() != checksums[split]:
        raise ValueError("Unexpected dataset snapshot")
    return duckdb.read_parquet(str(file)).project("label,text,source").fetchall()


def deduplicate(rows, excluded):
    unique = {}
    conflicts = set()
    for label, text, language in rows:
        key = lang_normalize(text)
        if not key or key in excluded:
            continue
        if key in unique and unique[key][0] != label:
            conflicts.add(key)
        unique.setdefault(key, (label, text, language))
    return [v for k, v in unique.items() if k not in conflicts]


def fit(folder):
    rows = deduplicate(read_rows(folder, "train"), set())
    print(len(rows), "training examples")
    y = np.array([label == "smish" for label, _, _ in rows])
    r, c, v = zip(*[(i, k, value) for i, (_, text, _) in enumerate(rows)
                    for k, value in lang_features(text).items()])
    x = csr_matrix((v, (r, c)), shape=(len(rows), LANG_DIM))
    model = LogisticRegression(C=12, max_iter=400, tol=1e-6).fit(x, y)
    scale = float(abs(model.coef_).max()) / 31
    weights = np.rint(model.coef_[0] / scale).astype("int8")
    data = base64.b64encode(zlib.compress(weights.tobytes(), 9)).decode()
    Path("language_weights.py").write_text(f"""# Derived from Shariul Islam's Bengali SMS Smishing Dataset (MIT). See README.
import array, base64, zlib
from multilingual import lang_features
lang_weights = array.array('b', zlib.decompress(base64.b64decode('{data}')))


def language_score(text):
    vector = lang_features(text)
    if len(vector) < 8:
        return None
    return {float(model.intercept_[0])!r} + {scale!r} * sum(lang_weights[k] * v for k, v in vector.items())
""")


if __name__ == "__main__":
    fit(Path(sys.argv[1]))
