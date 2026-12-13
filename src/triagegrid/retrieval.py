"""BM25 keyword retrieval over a small medical knowledge base (pure Python)."""
import json
import math
import re
from collections import Counter
from pathlib import Path

KNOWLEDGE_BASE = Path(__file__).parent / "data" / "medical_conditions.json"
STOPWORDS = set("a an and are as at be by for from has have i in is it its my of on or that the to "
                "was were will with am me do does not this so".split())


def tokenize(text: str) -> list:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS and len(w) > 1]


class Retriever:
    def __init__(self, path: Path = KNOWLEDGE_BASE, chunk=200, overlap=30):
        self.docs = []
        for entry in json.loads(path.read_text(encoding="utf-8")):
            words = entry.get("content", "").split()
            for i in range(0, len(words), chunk - overlap):
                self.docs.append({"title": entry.get("title", ""),
                                  "source": entry.get("source", "Medical Reference"),
                                  "content": " ".join(words[i:i + chunk])})
        self.tf = [Counter(tokenize(d["title"] + " " + d["content"])) for d in self.docs]
        self.df = Counter(term for tf in self.tf for term in tf)
        self.avg_len = sum(sum(tf.values()) for tf in self.tf) / len(self.tf)

    def _score(self, query: list, tf: Counter, k1=1.5, b=0.75) -> float:
        length, n, score = sum(tf.values()), len(self.docs), 0.0
        for term in query:
            f = tf.get(term, 0)
            if f:
                idf = math.log(1 + (n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * length / self.avg_len))
        return score

    def search(self, text: str, top_k: int = 5) -> list:
        query = tokenize(text)
        ranked = sorted(((self._score(query, tf), i) for i, tf in enumerate(self.tf)), reverse=True)
        return [self.docs[i] for score, i in ranked[:top_k] if score > 0]
