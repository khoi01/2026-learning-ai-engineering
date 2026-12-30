"""Advanced RAG helpers for Level 15.

Loads Level 14 sample files, then writes a small knowledge base used for
hybrid search, metadata filters, parent-child retrieval and evaluation.
Host tests without rank-bm25 or a cross-encoder get stand-ins with the
same lesson APIs.
"""

import math
import re
import sys
import types
from pathlib import Path

import embed_lab
import rag_lab  # noqa: F401  Writes sample files and RAG package stand-ins.

TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)
CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L-6-v2"

KB_ROWS = [
    {
        "id": "d1",
        "text": "Submit a complaint with the online form.",
        "department": "support",
        "parent_id": "complaints",
        "parent": "Complaint handling: submit a complaint with the online form. Keep the ticket number.",
    },
    {
        "id": "d2",
        "text": "Reset a password from the account page.",
        "department": "support",
        "parent_id": "accounts",
        "parent": "Account handling: reset a password from the account page. Then sign in again.",
    },
    {
        "id": "d3",
        "text": "Error ERR-42 means the printer is offline.",
        "department": "support",
        "parent_id": "devices",
        "parent": "Device handling: error ERR-42 means the printer is offline. Check the cable.",
    },
    {
        "id": "d4",
        "text": "Python is a programming language.",
        "department": "handbook",
        "parent_id": "handbook",
        "parent": "Staff handbook: Python is a programming language. The office is open from 9 to 5.",
    },
    {
        "id": "d5",
        "text": "The office is open from 9 to 5.",
        "department": "handbook",
        "parent_id": "handbook",
        "parent": "Staff handbook: Python is a programming language. The office is open from 9 to 5.",
    },
]


def write_kb(folder="."):
    root = Path(folder)
    lines = ["id,text,department,parent_id,parent"]
    texts = []
    for row in KB_ROWS:
        texts.append(row["text"])
        parent = row["parent"].replace(",", ";")
        lines.append(
            f"{row['id']},{row['text']},{row['department']},{row['parent_id']},{parent}"
        )
    (root / "kb.txt").write_text("\n".join(texts) + "\n", encoding="utf-8")
    (root / "kb.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _tokens(text):
    return TOKEN_RE.findall(str(text).lower())


class _PracticeBM25:
    def __init__(self, corpus, k1=1.5, b=0.75):
        self.corpus = [list(doc) for doc in corpus]
        self.k1 = k1
        self.b = b
        self.doc_len = [len(doc) or 1 for doc in self.corpus]
        self.avgdl = sum(self.doc_len) / max(len(self.doc_len), 1)
        self.df = {}
        for doc in self.corpus:
            for token in set(doc):
                self.df[token] = self.df.get(token, 0) + 1
        self.n = len(self.corpus)

    def get_scores(self, query):
        scores = []
        for index, doc in enumerate(self.corpus):
            score = 0.0
            tf = {}
            for token in doc:
                tf[token] = tf.get(token, 0) + 1
            for token in query:
                if token not in tf:
                    continue
                df = self.df.get(token, 0) or 1
                idf = math.log(1 + (self.n - df + 0.5) / (df + 0.5))
                freq = tf[token]
                denom = freq + self.k1 * (1 - self.b + self.b * self.doc_len[index] / self.avgdl)
                score += idf * (freq * (self.k1 + 1)) / denom
            scores.append(score)
        return scores


class _PracticeCrossEncoder:
    def __init__(self, model_name=CROSS_ENCODER, **kwargs):
        self.model_name = model_name
        self._model = embed_lab.PracticeTransformer()

    def predict(self, pairs):
        scores = []
        for query, document in pairs:
            query_vec = list(self._model.encode(query, normalize_embeddings=True))
            doc_vec = list(self._model.encode(document, normalize_embeddings=True))
            scores.append(sum(a * b for a, b in zip(query_vec, doc_vec)))
        return scores


def _install_module(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def _ensure_packages():
    try:
        import rank_bm25  # noqa: F401
    except Exception:
        _install_module("rank_bm25", BM25Okapi=_PracticeBM25)

    try:
        from sentence_transformers import CrossEncoder  # noqa: F401
    except Exception:
        module = sys.modules.get("sentence_transformers") or types.ModuleType("sentence_transformers")
        module.CrossEncoder = _PracticeCrossEncoder
        if not hasattr(module, "SentenceTransformer"):
            module.SentenceTransformer = embed_lab.PracticeTransformer
        sys.modules["sentence_transformers"] = module


_ensure_packages()
write_kb(".")
