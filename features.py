import re, math, zlib
from collections import Counter

DIM = 16384


def features(text):
    normalized = re.sub(r"\d+", "0", text.casefold())
    tokens = re.findall(r"[a-z0-9]+|[£$₹%!]", normalized)
    terms = ["w:" + word for word in tokens]
    for word in tokens:
        padded = "^" + word + "$"
        terms.extend(padded[i : i + 3] for i in range(len(word)))
    counts = Counter(zlib.crc32(t.encode()) % DIM for t in terms)
    norm = math.sqrt(sum(min(n, 3) ** 2 for n in counts.values())) or 1
    return {i: min(n, 3) / norm for i, n in counts.items()}
