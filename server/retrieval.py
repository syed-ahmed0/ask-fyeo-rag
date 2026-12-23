"""Small, deterministic BM25 index shared conceptually with the browser demo."""
import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STOP = set("a an the and or of to for in on at is are am be been being can could would should will do does did i me my you your we our it its that this what where when how who which if with about from by as have has had there so please want need get find tell someone before without left take check reset please".split())


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower().replace("co-op", "coop"))
    result = []
    for word in words:
        if word in STOP:
            continue
        if word == "classes":
            word = "class"
        elif len(word) > 5 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        result.append(word)
    return result


def load_documents():
    return json.loads((ROOT / "web" / "faq.json").read_text(encoding="utf-8"))


class BM25:
    def __init__(self, docs, k1=1.5, b=.75):
        self.docs = docs
        self.k1, self.b = k1, b
        self.index = [Counter(tokenize(d["title"] + " " + " ".join(d["keywords"]) + " " + d["answer"])) for d in docs]
        self.anchors = [set(tokenize(d["title"] + " " + " ".join(d["keywords"]))) for d in docs]
        self.lengths = [sum(c.values()) for c in self.index]
        self.avg = sum(self.lengths) / max(1, len(docs))
        self.df = Counter(t for c in self.index for t in c)

    def search(self, query, k=3, min_score=2.0):
        terms = set(tokenize(query))
        if not terms:
            return []
        ranked = []
        for doc, counts, length, anchors in zip(self.docs, self.index, self.lengths, self.anchors):
            hits = terms & counts.keys()
            score = sum(
                math.log(1 + (len(self.docs) - self.df[t] + .5) / (self.df[t] + .5))
                * counts[t] * (self.k1 + 1)
                / (counts[t] + self.k1 * (1 - self.b + self.b * length / self.avg))
                for t in hits
            )
            score += 1.25 * sum(math.log(1 + (len(self.docs) - self.df[t] + .5) / (self.df[t] + .5)) for t in hits & anchors)
            # Require useful evidence rather than answering every question with some unrelated text.
            if score >= min_score and len(hits) / len(terms) >= .30:
                ranked.append({**doc, "score": round(score, 4), "matched_terms": sorted(hits)})
        ranked.sort(key=lambda d: (-d["score"], d["id"]))
        return ranked[:k]
