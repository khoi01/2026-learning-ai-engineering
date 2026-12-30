"""Vector-database helpers for Level 13.

Docker lessons use FAISS, ChromaDB and Qdrant. Host tests without those
packages get small in-memory stand-ins with the same lesson APIs.
"""

import json
import math
import os
import sys
import types
from pathlib import Path

import embed_lab  # noqa: F401  Ensures the course encoder is available.

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
os.environ.setdefault("CHROMA_TELEMETRY", "False")


def _as_rows(vectors):
    if hasattr(vectors, "tolist"):
        vectors = vectors.tolist()
    if vectors and isinstance(vectors[0], (int, float)):
        return [list(vectors)]
    return [list(row) for row in vectors]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _l2(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _ensure_numpy():
    try:
        import numpy  # noqa: F401
        return
    except Exception:
        pass

    class Array(list):
        def __init__(self, data, dtype=None):
            rows = data.tolist() if hasattr(data, "tolist") else data
            if rows and isinstance(rows[0], (list, tuple)):
                super().__init__([Array(row) for row in rows])
            elif rows and hasattr(rows[0], "__iter__") and not isinstance(rows[0], (str, bytes)):
                super().__init__([Array(list(row)) for row in rows])
            else:
                super().__init__([float(value) for value in rows])

        @property
        def shape(self):
            if self and isinstance(self[0], list):
                return (len(self), len(self[0]))
            return (len(self),)

        def astype(self, dtype):
            return Array(self)

        def tolist(self):
            if self and isinstance(self[0], list):
                return [row.tolist() if hasattr(row, "tolist") else list(row) for row in self]
            return list(self)

    class Rng:
        def random(self, shape, dtype=None):
            rows, cols = shape
            data = [
                [((row + 1) * (col + 3) % 97) / 97 for col in range(cols)]
                for row in range(rows)
            ]
            return Array(data, dtype)

    module = types.ModuleType("numpy")
    module.float32 = "float32"
    module.array = lambda data, dtype=None: Array(data, dtype)
    module.asarray = module.array
    module.random = types.SimpleNamespace(default_rng=lambda seed=0: Rng())
    sys.modules["numpy"] = module


def _install_faiss():
    try:
        import faiss  # noqa: F401
        return True
    except Exception:
        pass

    class IndexFlatIP:
        def __init__(self, d):
            self.d = d
            self.vectors = []

        def add(self, vectors):
            self.vectors.extend(_as_rows(vectors))

        def search(self, queries, k):
            scores, ids = [], []
            for query in _as_rows(queries):
                ranked = sorted(
                    ((_dot(query, vector), index) for index, vector in enumerate(self.vectors)),
                    reverse=True,
                )[:k]
                scores.append([item[0] for item in ranked])
                ids.append([item[1] for item in ranked])
            return scores, ids

    class IndexFlatL2(IndexFlatIP):
        def search(self, queries, k):
            scores, ids = [], []
            for query in _as_rows(queries):
                ranked = sorted(
                    ((_l2(query, vector), index) for index, vector in enumerate(self.vectors)),
                )[:k]
                scores.append([item[0] for item in ranked])
                ids.append([item[1] for item in ranked])
            return scores, ids

    class IndexHNSWFlat(IndexFlatIP):
        def __init__(self, d, m):
            super().__init__(d)
            self.m = m
            self.hnsw = types.SimpleNamespace(efSearch=16)

    module = types.ModuleType("faiss")
    module.IndexFlatIP = IndexFlatIP
    module.IndexFlatL2 = IndexFlatL2
    module.IndexHNSWFlat = IndexHNSWFlat
    sys.modules["faiss"] = module
    return False


def _match_where(metadata, where):
    if not where:
        return True
    for key, expected in where.items():
        actual = (metadata or {}).get(key)
        if isinstance(expected, dict) and "$eq" in expected:
            if actual != expected["$eq"]:
                return False
        elif actual != expected:
            return False
    return True


class _PracticeCollection:
    def __init__(self, name, store):
        self.name = name
        self._store = store

    def add(self, ids, documents=None, embeddings=None, metadatas=None):
        documents = documents or [None] * len(ids)
        embeddings = _as_rows(embeddings or [])
        metadatas = metadatas or [None] * len(ids)
        for index, item_id in enumerate(ids):
            self._store[item_id] = {
                "id": item_id,
                "document": documents[index],
                "embedding": embeddings[index],
                "metadata": metadatas[index],
            }

    def update(self, ids, documents=None, embeddings=None, metadatas=None):
        for index, item_id in enumerate(ids):
            current = self._store[item_id]
            if documents is not None:
                current["document"] = documents[index]
            if embeddings is not None:
                current["embedding"] = _as_rows(embeddings)[index]
            if metadatas is not None:
                current["metadata"] = metadatas[index]

    def delete(self, ids):
        for item_id in ids:
            self._store.pop(item_id, None)

    def get(self, ids=None):
        items = [self._store[item_id] for item_id in (ids or self._store)]
        return {
            "ids": [item["id"] for item in items],
            "documents": [item["document"] for item in items],
            "metadatas": [item["metadata"] for item in items],
        }

    def query(self, query_embeddings, n_results=10, where=None):
        queries = _as_rows(query_embeddings)
        documents, ids, metadatas, distances = [], [], [], []
        for query in queries:
            ranked = []
            for item in self._store.values():
                if not _match_where(item["metadata"], where):
                    continue
                score = _dot(query, item["embedding"])
                ranked.append((score, item))
            ranked.sort(key=lambda pair: pair[0], reverse=True)
            chosen = ranked[:n_results]
            ids.append([item["id"] for _, item in chosen])
            documents.append([item["document"] for _, item in chosen])
            metadatas.append([item["metadata"] for _, item in chosen])
            distances.append([1.0 - score for score, _ in chosen])
        return {
            "ids": ids,
            "documents": documents,
            "metadatas": metadatas,
            "distances": distances,
        }


class _PracticeClient:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self._collections = {}
        if self.path:
            self.path.mkdir(parents=True, exist_ok=True)
            saved = self.path / "practice_chroma.json"
            if saved.exists():
                self._collections = json.loads(saved.read_text(encoding="utf-8"))

    def _persist(self):
        if not self.path:
            return
        saved = self.path / "practice_chroma.json"
        saved.write_text(json.dumps(self._collections), encoding="utf-8")

    def get_or_create_collection(self, name, metadata=None):
        store = self._collections.setdefault(name, {})
        collection = _PracticeCollection(name, store)
        original_add = collection.add
        original_update = collection.update
        original_delete = collection.delete

        def add(*args, **kwargs):
            original_add(*args, **kwargs)
            self._persist()

        def update(*args, **kwargs):
            original_update(*args, **kwargs)
            self._persist()

        def delete(*args, **kwargs):
            original_delete(*args, **kwargs)
            self._persist()

        collection.add = add
        collection.update = update
        collection.delete = delete
        return collection

    def create_collection(self, name, metadata=None):
        return self.get_or_create_collection(name, metadata)


def _install_chroma():
    try:
        import chromadb  # noqa: F401
        return True
    except Exception:
        module = types.ModuleType("chromadb")
        module.EphemeralClient = lambda: _PracticeClient()
        module.PersistentClient = lambda path: _PracticeClient(path)
        sys.modules["chromadb"] = module
        return False


class _PracticeQdrant:
    def __init__(self, location=":memory:"):
        self.location = location
        self._collections = {}

    def create_collection(self, collection_name, vectors_config):
        self._collections[collection_name] = {"config": vectors_config, "points": {}}

    def upsert(self, collection_name, points):
        store = self._collections[collection_name]["points"]
        for point in points:
            payload = getattr(point, "payload", None) or point.get("payload")
            vector = getattr(point, "vector", None) or point.get("vector")
            point_id = getattr(point, "id", None)
            if point_id is None:
                point_id = point.get("id")
            store[point_id] = {"id": point_id, "vector": list(vector), "payload": payload or {}}

    def search(self, collection_name, query_vector, limit=10, query_filter=None):
        store = self._collections[collection_name]["points"]
        ranked = []
        for point in store.values():
            if query_filter and not _qdrant_match(point["payload"], query_filter):
                continue
            ranked.append((_dot(list(query_vector), point["vector"]), point))
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        results = []
        for score, point in ranked[:limit]:
            results.append(types.SimpleNamespace(
                id=point["id"], score=score, payload=point["payload"]
            ))
        return results

    def query_points(self, collection_name, query, limit=10, query_filter=None):
        hits = self.search(collection_name, query, limit=limit, query_filter=query_filter)
        return types.SimpleNamespace(points=hits)

    def delete(self, collection_name, points_selector):
        store = self._collections[collection_name]["points"]
        ids = points_selector
        if hasattr(points_selector, "points"):
            ids = points_selector.points
        for point_id in ids:
            store.pop(point_id, None)


def _qdrant_match(payload, query_filter):
    must = getattr(query_filter, "must", None)
    if must is None and isinstance(query_filter, dict):
        must = query_filter.get("must", [])
    for condition in must or []:
        key = getattr(condition, "key", None) or condition.get("key")
        match = getattr(condition, "match", None) or condition.get("match")
        value = getattr(match, "value", None) if match is not None else None
        if value is None and isinstance(match, dict):
            value = match.get("value")
        if payload.get(key) != value:
            return False
    return True


def _install_qdrant():
    try:
        import qdrant_client  # noqa: F401
        return True
    except Exception:
        models = types.ModuleType("qdrant_client.models")

        class Distance:
            COSINE = "Cosine"
            DOT = "Dot"
            EUCLID = "Euclid"

        class VectorParams:
            def __init__(self, size, distance):
                self.size = size
                self.distance = distance

        class PointStruct:
            def __init__(self, id, vector, payload=None):
                self.id = id
                self.vector = vector
                self.payload = payload or {}

        class MatchValue:
            def __init__(self, value):
                self.value = value

        class FieldCondition:
            def __init__(self, key, match):
                self.key = key
                self.match = match

        class Filter:
            def __init__(self, must=None):
                self.must = must or []

        models.Distance = Distance
        models.VectorParams = VectorParams
        models.PointStruct = PointStruct
        models.MatchValue = MatchValue
        models.FieldCondition = FieldCondition
        models.Filter = Filter

        module = types.ModuleType("qdrant_client")
        module.QdrantClient = _PracticeQdrant
        module.models = models
        sys.modules["qdrant_client"] = module
        sys.modules["qdrant_client.models"] = models
        return False


_ensure_numpy()
USING_REAL_FAISS = _install_faiss()
USING_REAL_CHROMA = _install_chroma()
USING_REAL_QDRANT = _install_qdrant()
