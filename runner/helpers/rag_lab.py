"""RAG helpers for Level 14.

Docker lessons use pypdf, python-docx, LangChain splitters, HuggingFace
embeddings and Chroma. Host tests without those packages get small stand-ins
with the same lesson APIs. Sample source files are written into the run folder.
"""

import csv
import json
import math
import os
import sys
import types
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import embed_lab
import vector_lab  # noqa: F401  Installs Chroma stand-ins when needed.

MODEL = embed_lab.MODEL
SAMPLE_TEXT = (
    "Submit a complaint with the online form.\n"
    "Reset a password from the account page.\n"
    "Python is a programming language.\n"
)
SAMPLE_CSV = (
    "id,text,source\n"
    "doc-1,Submit a complaint with the online form.,procedures\n"
    "doc-2,Reset a password from the account page.,procedures\n"
    "doc-3,Python is a programming language.,handbook\n"
)


def write_pdf(path, text):
    lines = [line for line in str(text).splitlines() if line.strip()] or [str(text)]
    commands = ["BT /F1 12 Tf 40 740 Td"]
    for index, line in enumerate(lines):
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if index:
            commands.append("0 -18 Td")
        commands.append(f"({safe}) Tj")
    commands.append("ET")
    stream = "\n".join(commands).encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    parts = [b"%PDF-1.4\n"]
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(sum(len(part) for part in parts))
        parts.append(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = sum(len(part) for part in parts)
    parts.append(f"xref\n0 {len(objects) + 1}\n".encode())
    parts.append(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        parts.append(f"{offset:010d} 00000 n \n".encode())
    parts.append(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    Path(path).write_bytes(b"".join(parts))


def write_docx(path, paragraphs):
    body = []
    for paragraph in paragraphs:
        body.append(
            "<w:p><w:r><w:t xml:space=\"preserve\">"
            + escape(paragraph)
            + "</w:t></w:r></w:p>"
        )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>" + "".join(body) + "</w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document)


def write_samples(folder="."):
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=True)
    (root / "procedures.txt").write_text(SAMPLE_TEXT, encoding="utf-8")
    (root / "procedures.csv").write_text(SAMPLE_CSV, encoding="utf-8")
    write_pdf(root / "procedures.pdf", SAMPLE_TEXT)
    write_docx(
        root / "procedures.docx",
        [line for line in SAMPLE_TEXT.splitlines() if line.strip()],
    )
    (root / "complaint-ms.txt").write_text(
        "Hantar aduan melalui borang dalam talian.\n", encoding="utf-8"
    )


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def _document_class():
    try:
        from langchain_core.documents import Document
        return Document
    except Exception:
        class Document:
            def __init__(self, page_content, metadata=None):
                self.page_content = page_content
                self.metadata = metadata or {}
        return Document


Document = _document_class()


class _PracticeEmbeddings:
    def __init__(self, model_name=MODEL, model_kwargs=None, encode_kwargs=None, **kwargs):
        self.model_name = model_name
        self.encode_kwargs = encode_kwargs or {}
        self._model = embed_lab.PracticeTransformer(model_name)

    def embed_documents(self, texts):
        normalize = bool(self.encode_kwargs.get("normalize_embeddings"))
        vectors = self._model.encode(list(texts), normalize_embeddings=normalize)
        return [list(row) for row in vectors]

    def embed_query(self, text):
        return self.embed_documents([text])[0]


class _PracticeSplitter:
    def __init__(self, chunk_size=400, chunk_overlap=40, **kwargs):
        self.chunk_size = int(chunk_size)
        self.chunk_overlap = int(chunk_overlap)

    def split_text(self, text):
        text = str(text)
        if not text:
            return []
        chunks = []
        start = 0
        while start < len(text):
            end = min(len(text), start + self.chunk_size)
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = max(end - self.chunk_overlap, start + 1)
        return chunks

    def create_documents(self, texts, metadatas=None):
        docs = []
        for index, text in enumerate(texts):
            metadata = {}
            if metadatas and index < len(metadatas):
                metadata = dict(metadatas[index])
            for chunk in self.split_text(text):
                docs.append(Document(page_content=chunk, metadata=dict(metadata)))
        return docs

    def split_documents(self, documents):
        docs = []
        for document in documents:
            metadata = dict(getattr(document, "metadata", {}) or {})
            for chunk in self.split_text(document.page_content):
                docs.append(Document(page_content=chunk, metadata=dict(metadata)))
        return docs


class _PracticeRetriever:
    def __init__(self, store, k=2):
        self.store = store
        self.k = k

    def invoke(self, query):
        return self.store.similarity_search(query, k=self.k)


class _PracticeChroma:
    def __init__(
        self,
        collection_name="langchain",
        embedding_function=None,
        persist_directory=None,
        **kwargs,
    ):
        self.collection_name = collection_name
        self.embedding_function = embedding_function or _PracticeEmbeddings()
        self.persist_directory = Path(persist_directory) if persist_directory else None
        self._rows = []
        if self.persist_directory:
            self.persist_directory.mkdir(parents=True, exist_ok=True)
            saved = self.persist_directory / f"{collection_name}.json"
            if saved.exists():
                self._rows = json.loads(saved.read_text(encoding="utf-8"))

    def _persist(self):
        if not self.persist_directory:
            return
        saved = self.persist_directory / f"{self.collection_name}.json"
        saved.write_text(json.dumps(self._rows), encoding="utf-8")

    def add_texts(self, texts, metadatas=None, ids=None):
        vectors = self.embedding_function.embed_documents(list(texts))
        stored_ids = []
        for index, text in enumerate(texts):
            row_id = ids[index] if ids else f"id-{len(self._rows) + 1}"
            metadata = dict(metadatas[index]) if metadatas else {}
            self._rows = [row for row in self._rows if row["id"] != row_id]
            self._rows.append({
                "id": row_id,
                "text": text,
                "metadata": metadata,
                "embedding": vectors[index],
            })
            stored_ids.append(row_id)
        self._persist()
        return stored_ids

    def add_documents(self, documents, ids=None):
        texts = [doc.page_content for doc in documents]
        metadatas = [dict(getattr(doc, "metadata", {}) or {}) for doc in documents]
        return self.add_texts(texts, metadatas=metadatas, ids=ids)

    def delete(self, ids=None):
        if ids is None:
            self._rows = []
        else:
            wanted = set(ids)
            self._rows = [row for row in self._rows if row["id"] not in wanted]
        self._persist()

    def _ranked(self, query, filter=None):
        vector = self.embedding_function.embed_query(query)
        rows = self._rows
        if filter:
            rows = [
                row for row in rows
                if all(row["metadata"].get(key) == value for key, value in filter.items())
            ]
        return sorted(
            rows,
            key=lambda row: _cosine(vector, row["embedding"]),
            reverse=True,
        )

    def similarity_search(self, query, k=4, filter=None):
        return [
            Document(page_content=row["text"], metadata=dict(row["metadata"]))
            for row in self._ranked(query, filter=filter)[:k]
        ]

    def similarity_search_with_score(self, query, k=4, filter=None):
        vector = self.embedding_function.embed_query(query)
        return [
            (
                Document(page_content=row["text"], metadata=dict(row["metadata"])),
                1.0 - _cosine(vector, row["embedding"]),
            )
            for row in self._ranked(query, filter=filter)[:k]
        ]

    def as_retriever(self, search_kwargs=None):
        k = 2
        if search_kwargs and "k" in search_kwargs:
            k = int(search_kwargs["k"])
        return _PracticeRetriever(self, k=k)

    @classmethod
    def from_texts(
        cls,
        texts,
        embedding,
        metadatas=None,
        ids=None,
        collection_name="langchain",
        persist_directory=None,
        **kwargs,
    ):
        store = cls(
            collection_name=collection_name,
            embedding_function=embedding,
            persist_directory=persist_directory,
        )
        store.add_texts(texts, metadatas=metadatas, ids=ids)
        return store


class _PdfPage:
    def __init__(self, text):
        self._text = text

    def extract_text(self):
        return self._text


class _PdfReader:
    def __init__(self, path):
        raw = Path(path).read_bytes().decode("latin-1", "replace")
        texts = []
        for part in raw.split("(")[1:]:
            if ") Tj" in part:
                texts.append(part.split(") Tj", 1)[0])
        self.pages = [_PdfPage("\n".join(texts))]


class _DocxParagraph:
    def __init__(self, text):
        self.text = text


class _DocxDocument:
    def __init__(self, path):
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml").decode("utf-8")
        texts = []
        for part in xml.split("<w:t")[1:]:
            texts.append(part.split(">", 1)[1].split("</w:t>", 1)[0])
        self.paragraphs = [_DocxParagraph(text) for text in texts]


def _install_module(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def _ensure_packages():
    try:
        import langchain_huggingface  # noqa: F401
    except Exception:
        _install_module("langchain_huggingface", HuggingFaceEmbeddings=_PracticeEmbeddings)

    try:
        import langchain_text_splitters  # noqa: F401
    except Exception:
        _install_module(
            "langchain_text_splitters",
            RecursiveCharacterTextSplitter=_PracticeSplitter,
        )

    try:
        import langchain_chroma  # noqa: F401
    except Exception:
        _install_module("langchain_chroma", Chroma=_PracticeChroma)

    try:
        import pypdf  # noqa: F401
    except Exception:
        _install_module("pypdf", PdfReader=_PdfReader)

    try:
        import docx  # noqa: F401
    except Exception:
        _install_module("docx", Document=_DocxDocument)

    try:
        import langchain_core.documents  # noqa: F401
    except Exception:
        core = sys.modules.get("langchain_core") or types.ModuleType("langchain_core")
        documents = types.ModuleType("langchain_core.documents")
        documents.Document = Document
        core.documents = documents
        sys.modules["langchain_core"] = core
        sys.modules["langchain_core.documents"] = documents


_ensure_packages()
write_samples(".")
