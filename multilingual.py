"""Hashed Unicode word and character features shared by training and inference."""
import math
import re
import unicodedata
import zlib
from collections import Counter

LANG_DIM = 16384


def lang_normalize(text):
    text = unicodedata.normalize("NFKC", text.casefold())
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    text = re.sub(r"(?:https?://|www\.)\S+|\b[\w.-]+\.(?:com|net|org|in|bd|ly|xyz|top|shop)\b\S*", " urltoken ", text)
    return " ".join(re.sub(r"\d+", "0", text).split())


def lang_features(text):
    words = re.findall(r"[a-z0-9\u0980-\u09e5\u09f0-\u09ff]+", lang_normalize(text))
    terms = ["w:" + w for w in words]
    for word in words:
        padded = "^" + word + "$"
        terms.extend(padded[i:i+3] for i in range(len(word)))
    counts = Counter(zlib.crc32(t.encode()) % LANG_DIM for t in terms)
    norm = math.sqrt(sum(min(n, 2)**2 for n in counts.values())) or 1
    return {k: min(n, 2)/norm for k, n in counts.items()}
