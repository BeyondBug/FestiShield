"""Rebuild the portable classifier with a deterministic holdout."""

import hashlib, io, json, urllib.request, zipfile, base64, zlib, sys, re
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from features import features, DIM

url = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
data = (
    Path(sys.argv[1]).read_bytes()
    if len(sys.argv) > 1
    else urllib.request.urlopen(url, timeout=30).read()
)
assert (
    hashlib.sha256(data).hexdigest()
    == "1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3"
)
lines = zipfile.ZipFile(io.BytesIO(data)).read("SMSSpamCollection").decode().split("\n")
rows = {}
for line in lines:
    if "\t" not in line:
        continue
    label, s = line.split("\t", 1)
    key = re.sub(r"\d+", "0", " ".join(s.lower().split()))
    rows.setdefault(key, int(label == "spam"))
keys = list(rows)
y = np.array(list(rows.values()))
a, b = train_test_split(
    np.arange(len(keys)), stratify=y, test_size=0.2, random_state=42
)
r, c, v = zip(
    *[(i, k, val) for i, key in enumerate(keys) for k, val in features(key).items()]
)
X = csr_matrix((v, (r, c)), shape=(len(keys), DIM))
from threadpoolctl import threadpool_limits

with threadpool_limits(limits=1):
    model = LogisticRegression(C=30, max_iter=400, tol=1e-7).fit(X[a], y[a])
scale = max(abs(model.coef_[0])) / 127
q = np.round(model.coef_[0] / scale).astype("int8")
bias = float(model.intercept_[0])
pred = X[b] @ q * scale + bias >= 0
p, r, f, _ = precision_recall_fscore_support(y[b], pred, average="binary")
metrics = dict(
    train=len(a),
    holdout=len(b),
    precision=p,
    recall=r,
    f1=f,
    confusion=confusion_matrix(y[b], pred).tolist(),
)
print(metrics)
Path("metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
blob = base64.b64encode(zlib.compress(q.tobytes(), 9)).decode()
Path(
    "sms_model.py"
).write_text(f"""# Learned weights from UCI SMS Spam Collection, CC BY 4.0. See README.
import base64, array, zlib
from features import features
weights=array.array('b',zlib.decompress(base64.b64decode('{blob}')))
def sms_vote(message):
    vector=features(message)
    if len(vector)<8: return 'Limited vocabulary'
    logit={bias!r}+{float(scale)!r}*sum(weights[k]*v for k,v in vector.items())
    return 'Scam-like' if logit>=0 else 'Routine-like' if logit<-2 else 'Mixed'
""")
