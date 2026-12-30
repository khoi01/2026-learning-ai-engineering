"""Load the course embedding model for Level 12 lessons.

When sentence-transformers and paraphrase-multilingual-MiniLM-L12-v2 are
installed, lessons use that real model. Local tests without those packages
fall back to a small practice encoder with the same 384 dimensions.
"""

import math
import os
import re
import sys
import types
import warnings
import zlib

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DIM = 384
TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)

CONCEPTS = {
    0: {
        "aduan", "complaint", "complain", "membuat", "submit", "hantar",
        "bagaimana", "cara", "how",
    },
    1: {"python", "programming", "language", "bahasa", "pengaturcaraan"},
    2: {"open", "buka", "hours", "waktu", "kedai", "shop", "cafe"},
    3: {"password", "kata", "laluan", "reset", "tukar", "login", "log"},
    4: {"refund", "bayaran", "bayar", "payment", "wang", "money"},
}

loads = []
calls = []
_cache = {}
_real_loader = None

if os.path.isdir(os.environ.get("HF_HOME", "/opt/huggingface")):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("JOBLIB_MULTIPROCESSING", "0")
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")
warnings.filterwarnings("ignore", message=".*joblib will operate in serial mode.*")


class Vector(list):
    @property
    def shape(self):
        return (len(self),)

    def tolist(self):
        return list(self)


class VectorBatch(list):
    @property
    def shape(self):
        rows = len(self)
        cols = len(self[0]) if self else 0
        return (rows, cols)

    def tolist(self):
        return [list(row) for row in self]


def _tokens(text):
    return TOKEN_RE.findall(str(text).lower())


def _embed_one(text):
    vec = [0.0] * DIM
    tokens = _tokens(text)
    for token in tokens:
        placed = False
        for index, words in CONCEPTS.items():
            if token in words:
                vec[index] += 1.0
                placed = True
        slot = 16 + (zlib.adler32(token.encode("utf-8")) % 180)
        vec[slot] += 0.35 if placed else 0.8
        vec[220 + (len(token) % 40)] += 0.05
    if not tokens:
        vec[DIM - 1] = 1.0
    return vec


def _norm(vec):
    length = math.sqrt(sum(value * value for value in vec)) or 1.0
    return [value / length for value in vec]


def _practice_encode(texts, normalize_embeddings=False):
    single = isinstance(texts, str)
    items = [texts] if single else list(texts)
    rows = []
    for text in items:
        vec = _embed_one(text)
        if normalize_embeddings:
            vec = _norm(vec)
        rows.append(Vector(vec))
    if single:
        return rows[0]
    return VectorBatch(rows)


def _record(texts, normalize_embeddings):
    items = [texts] if isinstance(texts, str) else list(texts)
    calls.append({
        "texts": items,
        "normalize_embeddings": bool(normalize_embeddings),
        "count": len(items),
    })


class PracticeTransformer:
    def __init__(self, model_name_or_path=MODEL, *args, **kwargs):
        name = str(model_name_or_path)
        loads.append(name)
        self.model_name = name

    def encode(self, sentences, normalize_embeddings=False, **kwargs):
        _record(sentences, normalize_embeddings)
        return _practice_encode(sentences, normalize_embeddings=normalize_embeddings)

    def get_sentence_embedding_dimension(self):
        return DIM


class RealTransformer:
    def __init__(self, model_name_or_path=MODEL, *args, **kwargs):
        name = str(model_name_or_path)
        loads.append(name)
        cached = _cache.get(name)
        if cached is None:
            cached = _real_loader(name, *args, **kwargs)
            _cache[name] = cached
        self._model = cached
        self.model_name = name

    def encode(self, sentences, normalize_embeddings=False, **kwargs):
        _record(sentences, normalize_embeddings)
        return self._model.encode(
            sentences, normalize_embeddings=normalize_embeddings, **kwargs
        )

    def get_sentence_embedding_dimension(self):
        return self._model.get_sentence_embedding_dimension()


def _install():
    global _real_loader
    try:
        import sentence_transformers as st
        _real_loader = st.SentenceTransformer
        st.SentenceTransformer = RealTransformer
        return True
    except Exception:
        module = types.ModuleType("sentence_transformers")
        module.SentenceTransformer = PracticeTransformer
        module.__all__ = ["SentenceTransformer"]
        sys.modules["sentence_transformers"] = module
        return False


USING_REAL_MODEL = _install()
