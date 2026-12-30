import executor
import pytest


def test_success_and_unicode():
    result = executor.execute("print('hello ✓')")
    assert result["status"] == "ok" and result["stdout"] == "hello ✓\n"


@pytest.mark.parametrize("code, name", [("print(", "SyntaxError"), ("1/0", "ZeroDivisionError"),
                                        ("input()", "EOFError")])
def test_errors_hide_harness(code, name):
    result = executor.execute(code)
    assert result["status"] == "error"
    assert name in result["stderr"] and "harness.py" not in result["stderr"]


def test_supporting_files():
    files = {"pkg/__init__.py": "", "pkg/mod.py": "def boom():\n    return 1 / 0\n"}
    assert executor.execute("import pkg.mod\nprint('ok')", files=files)["stdout"] == "ok\n"
    err = executor.execute("from pkg.mod import boom\nboom()", files=files)["stderr"]
    assert 'File "pkg' in err and "ZeroDivisionError" in err
    data = {"in-box/a.1.csv": "x,y\n"}
    assert executor.execute("print(open('in-box/a.1.csv').read())", files=data)["stdout"].startswith("x,y")
    for name in ("../x.py", "/x.py", "main.py", "a/../../x.txt", "x.exe", ".secret", "x.env.sh"):
        with pytest.raises(ValueError):
            executor.execute("", files={name: ""})


def test_sql_fixtures_and_helpers():
    files = {"t.sql": "CREATE TABLE t (x); INSERT INTO t VALUES (7);"}
    code = "import sqlite3; print(sqlite3.connect('t.db').execute('select x from t').fetchone())"
    assert executor.execute(code, files=files)["stdout"] == "(7,)\n"

    code = ("import requests\n"
            "base = 'https://jsonplaceholder.typicode.com'\n"
            "print(requests.get(base + '/posts/999', timeout=3).status_code)\n"
            "print(requests.post(base + '/posts', json={'title': 'x'}, timeout=3).json()['id'])\n"
            "try:\n    requests.get(base + '/users/50').raise_for_status()\n"
            "except requests.HTTPError as e:\n    print(e.response.status_code)")
    assert executor.execute(code, helpers=["jsonplaceholder"])["stdout"] == "404\n101\n404\n"
    with pytest.raises(ValueError):
        executor.execute("", helpers=["os"])


def test_flask_helper():
    code = ("from flask import Flask\napp = Flask(__name__)\n"
            "@app.get('/bad')\ndef bad():\n    return 1 / 0\napp.run()\n")
    result = executor.execute(code, helpers=["flask_lab"])
    assert result["status"] == "ok" and "skipped" in result["stdout"]

    result = executor.execute(code + "app.test_client().get('/bad')", helpers=["flask_lab"])
    assert result["status"] == "error" and "ZeroDivisionError" in result["stderr"]
    assert "werkzeug" not in result["stderr"]

    check = "from flask_lab import client\nclient(user).send('GET', '/bad', 200)"
    result = executor.execute(code, mode="check", check=check, helpers=["flask_lab"])
    assert result["stdout"] == "" and "ZeroDivisionError" in result["check_error"]


def test_ollama_practice_model():
    code = (
        "import requests\n"
        "tags = requests.get('http://127.0.0.1:11434/api/tags', timeout=5)\n"
        "print(tags.json()['models'][0]['name'])\n"
        "reply = requests.post('http://127.0.0.1:11434/api/chat', json={\n"
        "    'model': 'qwen2.5:0.5b',\n"
        "    'messages': [{'role': 'user', 'content': 'What is a large language model?'}],\n"
        "    'stream': False,\n"
        "}, timeout=5)\n"
        "print(reply.status_code)\n"
        "print(reply.json()['message']['content'])\n"
    )
    result = executor.execute(code, helpers=["ollama_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"].startswith("qwen2.5:0.5b\n200\n")
    assert "next token" in result["stdout"]

    check = (
        "import ollama_lab\n"
        "assert ollama_lab.calls[-1]['path'] == '/api/chat'\n"
        "assert ollama_lab.calls[-1]['body']['messages'][-1]['role'] == 'user'\n"
    )
    result = executor.execute(code, mode="check", check=check, helpers=["ollama_lab"])
    assert result["status"] == "ok" and not result["check_error"]


def test_ollama_generate_stream_and_cli():
    code = (
        "import requests\n"
        "reply = requests.post('http://127.0.0.1:11434/api/generate', json={\n"
        "    'model': 'qwen2.5:0.5b', 'prompt': 'Say hello', 'stream': True,\n"
        "}, timeout=5)\n"
        "text = ''.join(__import__('json').loads(line)['response'] for line in reply.text.splitlines() if line)\n"
        "print(text)\n"
    )
    result = executor.execute(code, helpers=["ollama_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert "Hello" in result["stdout"]

    cli = executor.execute(
        "import ollama_lab\nollama_lab.preview_cli()",
        files={"commands.txt": "ollama pull qwen2.5:0.5b\nollama list\n"},
        helpers=["ollama_lab"],
    )
    assert cli["status"] == "ok" and "qwen2.5:0.5b" in cli["stdout"]


def test_embed_lab_encoder():
    code = (
        "from sentence_transformers import SentenceTransformer\n"
        "model = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')\n"
        "embeddings = model.encode([\n"
        "    'Bagaimana cara membuat aduan?',\n"
        "    'How do I submit a complaint?',\n"
        "    'Python is a programming language.',\n"
        "], normalize_embeddings=True)\n"
        "print(embeddings.shape)\n"
        "related = sum(x * y for x, y in zip(embeddings[0], embeddings[1]))\n"
        "unrelated = sum(x * y for x, y in zip(embeddings[0], embeddings[2]))\n"
        "print(related > unrelated)\n"
    )
    result = executor.execute(code, helpers=["embed_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"] == "(3, 384)\nTrue\n"


def test_vector_lab_standin_search():
    code = (
        "import faiss, numpy as np, chromadb\n"
        "from qdrant_client import QdrantClient\n"
        "from qdrant_client.models import Distance, PointStruct, VectorParams\n"
        "vectors = np.asarray([[1, 0, 0], [0, 1, 0]], dtype='float32')\n"
        "index = faiss.IndexFlatIP(3)\n"
        "index.add(vectors)\n"
        "_, ids = index.search(np.asarray([[0.9, 0.1, 0]], dtype='float32'), 1)\n"
        "print(int(ids[0][0]))\n"
        "client = chromadb.EphemeralClient()\n"
        "collection = client.get_or_create_collection('docs')\n"
        "collection.add(ids=['a', 'b'], documents=['one', 'two'], embeddings=[[1, 0, 0], [0, 1, 0]])\n"
        "print(collection.query(query_embeddings=[[0.9, 0.1, 0]], n_results=1)['documents'][0][0])\n"
        "qdrant = QdrantClient(':memory:')\n"
        "qdrant.create_collection('docs', vectors_config=VectorParams(size=3, distance=Distance.COSINE))\n"
        "qdrant.upsert('docs', [PointStruct(id=1, vector=[1, 0, 0], payload={'text': 'one'})])\n"
        "print(qdrant.query_points('docs', query=[0.9, 0.1, 0], limit=1).points[0].payload['text'])\n"
    )
    result = executor.execute(code, helpers=["vector_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"] == "0\none\none\n"


def test_rag_lab_standin_pipeline():
    code = (
        "from pypdf import PdfReader\n"
        "from langchain_text_splitters import RecursiveCharacterTextSplitter\n"
        "from langchain_huggingface import HuggingFaceEmbeddings\n"
        "from langchain_chroma import Chroma\n"
        "text = PdfReader('procedures.pdf').pages[0].extract_text()\n"
        "print('complaint' in text.lower())\n"
        "chunks = RecursiveCharacterTextSplitter(chunk_size=40, chunk_overlap=8).split_text(text)\n"
        "print(len(chunks) > 1)\n"
        "embeddings = HuggingFaceEmbeddings(\n"
        "    model_name='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',\n"
        "    encode_kwargs={'normalize_embeddings': True},\n"
        ")\n"
        "store = Chroma.from_texts(\n"
        "    ['Submit a complaint with the online form.', 'Python is a programming language.'],\n"
        "    embeddings,\n"
        ")\n"
        "print(store.similarity_search('Bagaimana cara membuat aduan?', k=1)[0].page_content)\n"
    )
    result = executor.execute(code, helpers=["embed_lab", "rag_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"] == "True\nTrue\nSubmit a complaint with the online form.\n"


def test_adv_rag_lab_standin_pipeline():
    code = (
        "from rank_bm25 import BM25Okapi\n"
        "from sentence_transformers import CrossEncoder\n"
        "texts = [line.strip() for line in open('kb.txt', encoding='utf-8') if line.strip()]\n"
        "bm25 = BM25Okapi([text.lower().split() for text in texts])\n"
        "scores = bm25.get_scores(['err-42'])\n"
        "best = max(range(len(texts)), key=lambda index: scores[index])\n"
        "print(texts[best])\n"
        "reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')\n"
        "pairs = [('How do I submit a complaint?', text) for text in texts]\n"
        "rerank = reranker.predict(pairs)\n"
        "best = max(range(len(texts)), key=lambda index: rerank[index])\n"
        "print(texts[best])\n"
    )
    result = executor.execute(code, helpers=["embed_lab", "rag_lab", "adv_rag_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"] == (
        "Error ERR-42 means the printer is offline.\n"
        "Submit a complaint with the online form.\n"
    )


def test_toolnode_pipeline():
    code = (
        "from langchain_core.messages import AIMessage, HumanMessage\n"
        "from langchain_core.tools import tool\n"
        "from langgraph.graph import StateGraph, START, END, MessagesState\n"
        "from langgraph.prebuilt import ToolNode\n"
        "@tool\n"
        "def lookup_price(item: str) -> str:\n"
        "    '''Return the price of a menu item.'''\n"
        "    return 'RM4'\n"
        "builder = StateGraph(MessagesState)\n"
        "builder.add_node('tools', ToolNode([lookup_price]))\n"
        "builder.add_edge(START, 'tools')\n"
        "builder.add_edge('tools', END)\n"
        "request = AIMessage(content='', tool_calls=[{'name': 'lookup_price', 'args': {'item': 'tea'}, 'id': 'call_1', 'type': 'tool_call'}])\n"
        "result = builder.compile().invoke({'messages': [HumanMessage(content='price of tea?'), request]})\n"
        "print(result['messages'][-1].content)\n"
    )
    result = executor.execute(code, helpers=["graph_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"] == "RM4\n"


def test_graph_lab_pipeline():
    code = (
        "from typing import TypedDict\n"
        "from langgraph.graph import StateGraph, START, END\n"
        "class State(TypedDict):\n"
        "    text: str\n"
        "def clean(state: State):\n"
        "    return {'text': state['text'].strip()}\n"
        "builder = StateGraph(State)\n"
        "builder.add_node('clean', clean)\n"
        "builder.add_edge(START, 'clean')\n"
        "builder.add_edge('clean', END)\n"
        "print(builder.compile().invoke({'text': '  hello  '})['text'])\n"
    )
    result = executor.execute(code, helpers=["graph_lab"])
    assert result["status"] == "ok", result["stderr"]
    assert result["stdout"] == "hello\n"


def test_git_lab():
    script = ('git init\ngit add .\ngit commit -m "one"\ngit checkout -b side\n'
              'edit app.py more\ngit commit -am "two"\ngit switch main\nedit README.md more\n'
              'git commit -am "three"\ngit merge side\n')
    code = "import git_lab\ngit_lab.preview()"
    result = executor.execute(code, files={"commands.txt": script}, helpers=["git_lab"])
    assert result["stdout"].endswith("Merged side into main\n"), result
    result = executor.execute(code, files={"commands.txt": "git status"}, helpers=["git_lab"])
    assert result["status"] == "error" and "git init" in result["stderr"]
    check = "import git_lab\nassert git_lab.load().history()[0]['message'] == \"Merge branch 'side'\""
    result = executor.execute(code, mode="check", check=check, files={"commands.txt": script},
                              helpers=["git_lab"])
    assert result["status"] == "ok" and not result["check_error"] and not result["stdout"]


def test_infinite_loop_times_out():
    result = executor.execute("while True: pass", timeout=1)
    assert result["status"] == "timeout"


@pytest.mark.parametrize("code", ["while True: print('spam' * 20)", "print('x' * 100000)"])
def test_output_limit(code):
    result = executor.execute(code)
    assert result["status"] == "output_limit"
    assert len(result["stdout"]) <= executor.MAX_OUTPUT


def test_check_mode():
    result = executor.execute("a = int(input('A? '))\nprint(a)", "4", mode="check",
                              check="assert user['a'] == 5, 'needs five'")
    assert result["stdout"] == "4\n" and result["check_error"] == "needs five"
