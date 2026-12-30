# **From Zero to Hero (AI Engineering) – Python, Ollama, LangChain, LangGraph & RAG**

This fast-track roadmap focuses on building practical AI applications using locally hosted LLMs with Ollama, multilingual embeddings with Sentence Transformers, LangChain for LLM orchestration, and LangGraph for stateful AI workflows.

The course is organised as **levels**. Levels 1–18 match the lessons in this project. Level 10 is **Ollama: Local LLM Engineering**. Level 11 is **LangChain Fundamentals**. Level 12 is **Embedding Engineering**. Level 13 is **Vector Database Engineering**. Level 14 is **RAG Engineering Fundamentals**. Level 15 is **Advanced RAG Engineering**. Level 16 is **LangGraph Fundamentals**. Level 17 is **AI Agents and Tool Calling**. Level 18 is **Agentic RAG with LangGraph**. Later levels continue the same sequence.

## **Learning priority labels**

| Label          | Meaning                                 |
| -------------- | --------------------------------------- |
| **CORE**       | Mandatory knowledge before proceeding   |
| **HANDS-ON**   | Mandatory practical implementation      |
| **FAST-TRACK** | Learn the essentials and move forward   |
| **OPTIONAL**   | Can be skipped initially                |
| **ADVANCED**   | Learn after completing the core roadmap |
| **PROJECT**    | Practical assessment for the level      |

## **Level 01 — Python Fundamentals**

**Duration: 1 day | Difficulty: Beginner**

| ID  | Topic                 | Priority   |
| --- | --------------------- | ---------- |
| 01  | Python installation   | CORE       |
| 02  | Hello World           | CORE       |
| 03  | Variables             | CORE       |
| 04  | Data types            | CORE       |
| 05  | User input            | CORE       |
| 06  | Type conversion       | CORE       |
| 07  | Operators             | FAST-TRACK |
| 08  | String manipulation   | CORE       |
| 09  | Comments              | FAST-TRACK |

**L01-PROJECT:** Write a short script that reads a few values, converts their types and prints a formatted summary.

## **Level 02 — Control Flow**

**Duration: 1 day | Difficulty: Beginner**

| ID  | Topic                   | Priority |
| --- | ----------------------- | -------- |
| 10  | Conditional statements  | CORE     |
| 11  | For loops               | CORE     |
| 12  | While loops             | CORE     |
| 13  | Loop control            | CORE     |
| 14  | Nested loops            | CORE     |
| 15  | Nested conditions       | CORE     |

**L02-PROJECT:** Build a small menu program that branches on user choices and repeats until the user quits.

## **Level 03 — Data Structures**

**Duration: 1 day | Difficulty: Beginner**

| ID  | Topic                      | Priority   |
| --- | -------------------------- | ---------- |
| 16  | Lists                      | CORE       |
| 17  | Tuples                     | CORE       |
| 18  | Dictionaries               | CORE       |
| 19  | Sets                       | CORE       |
| 20  | List comprehension         | FAST-TRACK |
| 21  | Sorting                    | CORE       |
| 22  | Data structure iteration   | CORE       |

**L03-PROJECT:** Store a small catalogue in lists and dictionaries, then search, sort and print it.

## **Level 04 — Functions and Modules**

**Duration: 1 day | Difficulty: Beginner**

| ID  | Topic             | Priority |
| --- | ----------------- | -------- |
| 23  | Functions         | CORE     |
| 24  | Parameters        | CORE     |
| 25  | Return values     | CORE     |
| 26  | Default arguments | CORE     |
| 27  | Variable scope    | CORE     |
| 28  | Lambda functions  | OPTIONAL |
| 29  | Type hints        | CORE     |
| 30  | Modules           | CORE     |
| 31  | Packages          | CORE     |

**L04-PROJECT:** Split a calculator or text utility into functions with type hints, then import them from a module.

## **Level 05 — File Handling and Error Handling**

**Duration: 1 day | Difficulty: Beginner**

| ID  | Topic                          | Priority |
| --- | ------------------------------ | -------- |
| 32  | Read text files                | CORE     |
| 33  | Write text files               | CORE     |
| 34  | CSV files                      | HANDS-ON |
| 35  | JSON files                     | HANDS-ON |
| 36  | Exception handling             | CORE     |
| 37  | File and directory management  | CORE     |
| 38  | Date and time                  | FAST-TRACK |

**L05-PROJECT:** Build a Python document reader that accepts text files and returns structured JSON.

## **Level 06 — Object-Oriented Programming (OOP)**

**Duration: 1 day | Difficulty: Beginner**

| ID  | Topic             | Priority |
| --- | ----------------- | -------- |
| 39  | Classes and objects | CORE   |
| 40  | Constructors      | CORE     |
| 41  | Attributes        | CORE     |
| 42  | Methods           | CORE     |
| 43  | Inheritance       | CORE     |
| 44  | Encapsulation     | CORE     |
| 45  | Polymorphism      | CORE     |
| 46  | Abstraction       | FAST-TRACK |

**L06-PROJECT:** Model a small domain with classes, then use inheritance or a shared method on more than one class.

## **Level 07 — Practical Python Development**

**Duration: 2 days | Difficulty: Beginner to Intermediate**

| ID  | Topic                      | Priority   |
| --- | -------------------------- | ---------- |
| 47  | Package management         | CORE       |
| 48  | Virtual environment        | CORE       |
| 49  | Dependencies               | CORE       |
| 50  | Environment variables      | CORE       |
| 51  | Python project structure   | CORE       |
| 52  | Git fundamentals           | FAST-TRACK |
| 53  | Database connection        | CORE       |
| 54  | CRUD operations            | HANDS-ON   |
| 55  | HTTP requests              | CORE       |
| 56  | REST API                   | CORE       |
| 57  | Pydantic data validation   | CORE       |
| 58  | Asynchronous Python        | FAST-TRACK |
| 59  | Logging                    | CORE       |
| 60  | Debugging                  | CORE       |
| 61  | Unit testing               | FAST-TRACK |

**L07-PROJECT:** Build a small Python tool that stores records in SQLite, reads settings from the environment and calls a public REST API.

## **Level 08 — Application Development**

**Duration: 2 days | Difficulty: Beginner to Intermediate**

| ID  | Topic                 | Priority |
| --- | --------------------- | -------- |
| 62  | Flask                 | HANDS-ON |
| 63  | REST API with Flask   | HANDS-ON |
| 64  | HTML templates        | HANDS-ON |
| 65  | MVC architecture      | CORE     |
| 66  | Authentication        | CORE     |
| 67  | Database integration  | HANDS-ON |
| 68  | Docker                | HANDS-ON |
| 69  | Docker Compose        | HANDS-ON |
| 70  | Deployment            | CORE     |

**L08-PROJECT:** Build a Dockerised Flask app with a REST API, templates, login and SQLite.

## **Level 09 — Large Language Model Fundamentals**

**Duration: 2 days | Difficulty: Beginner**

| ID  | Topic                               | Priority   |
| --- | ----------------------------------- | ---------- |
| 71  | What is an LLM?                     | CORE       |
| 72  | Generative AI fundamentals          | CORE       |
| 73  | Transformer architecture concepts   | FAST-TRACK |
| 74  | Tokens and tokenisation             | CORE       |
| 75  | Context windows                     | CORE       |
| 76  | LLM inference                       | CORE       |
| 77  | Temperature                         | CORE       |
| 78  | Top-K and Top-P                     | FAST-TRACK |
| 79  | System, user and assistant messages | CORE       |
| 80  | Prompt engineering                  | CORE       |
| 81  | Zero-shot prompting                 | CORE       |
| 82  | Few-shot prompting                  | CORE       |
| 83  | Structured output                   | CORE       |
| 84  | Hallucination                       | CORE       |
| 85  | Model quantisation                  | FAST-TRACK |
| 86  | GPU vs CPU inference                | FAST-TRACK |
| 87  | Fine-tuning concepts                | OPTIONAL   |

Levels 1–8 use the light Docker stack. Levels 9–11 and Levels 14–18 can use the same stack with a practice chat model. Start the `ai` profile when you want the real local model. Levels 12, 13, 14, 15 and 18 use the real embedding model baked into the runner image. Level 15 also uses the baked-in cross-encoder for reranking. Level 16 uses LangGraph in the runner image. Level 17 uses LangGraph tools, a read-only database lookup, and the practice REST API. Level 18 puts retrieval inside a LangGraph workflow.

**L09-PROJECT:** Create prompts that generate consistent, validated JSON responses.

## **Level 10 — Ollama: Local LLM Engineering**

**Duration: 3 days | Difficulty: Beginner to Intermediate**

Install and run Ollama, pull a small model, and call it from the command line, the REST API and Python. The light stack still uses a practice model. Start the `ai` profile for the real local model.

Ollama serves that model at `http://127.0.0.1:11434`. This course runs Ollama in Docker. The `ollama` program lives inside the container. With the AI profile running, the API is published on this machine, and the command line is reached through the container:

```bash
docker compose --profile ai up --build -d
docker compose --profile ai exec ollama ollama --version
docker compose --profile ai exec ollama ollama list
```

Open `http://127.0.0.1:11434/api/version` to confirm the server answers. The course model is `qwen2.5:0.5b`, chosen because it can run on a CPU. The AI profile downloads it into the `ollama-data` volume.

| ID  | Topic                           | Priority |
| --- | ------------------------------- | -------- |
| 88  | Install Ollama                  | HANDS-ON |
| 89  | Download LLM models             | HANDS-ON |
| 90  | Ollama CLI                      | CORE     |
| 91  | Model selection                 | CORE     |
| 92  | Ollama REST API                 | CORE     |
| 93  | The /api/generate endpoint      | HANDS-ON |
| 94  | The /api/chat endpoint          | HANDS-ON |
| 95  | Python Ollama SDK               | HANDS-ON |
| 96  | Streaming responses             | CORE     |
| 97  | Conversation history            | CORE     |
| 98  | System prompt configuration     | CORE     |
| 99  | Ollama Modelfile                | HANDS-ON |
| 100 | Structured JSON output          | HANDS-ON |
| 101 | Tool calling                    | CORE     |
| 102 | Ollama Docker deployment        | HANDS-ON |
| 103 | Model persistence               | CORE     |
| 104 | CPU and GPU resource management | CORE     |
| 105 | Inference benchmarking          | ADVANCED |

### **Local commands**

```bash
docker compose --profile ai exec ollama ollama pull qwen2.5:0.5b
docker compose --profile ai exec ollama ollama show qwen2.5:0.5b
docker compose --profile ai exec ollama ollama run qwen2.5:0.5b "Say hello"
```

`ollama pull` stores the model. `ollama list` shows what is already stored. `ollama show` reports the family, size and quantisation. `ollama run` sends one prompt and prints the reply. In the lesson editor, the same commands go in `commands.txt` and a practice command line carries them out.

### **REST API**

Programs call the same server over HTTP. Lesson code may use these five endpoints. Pulling or deleting models from a lesson stays blocked.

| Method | Path            | Purpose                |
| ------ | --------------- | ---------------------- |
| `GET`  | `/api/version`  | Server version         |
| `GET`  | `/api/tags`     | Downloaded models      |
| `POST` | `/api/show`     | Details for one model  |
| `POST` | `/api/generate` | Continue a prompt      |
| `POST` | `/api/chat`     | Reply to a message list |

`/api/generate` returns the continuation in `response`. `/api/chat` returns the assistant message in `message.content`. Set `stream` to `False` for one JSON object. With streaming left on, each line is a JSON object and the last line has `"done": true`.

Ollama does not keep the previous request. A conversation sends the earlier user and assistant turns again. A system message, or the `system` field on `/api/generate`, holds the standing instructions.

### **Python implementation**

The lesson editor provides `import ollama`. On your own computer, install the package with `python -m pip install ollama`. Dictionary access works in both.

```python
import ollama

models = ollama.list()["models"]
print("Model:", models[0]["name"])
reply = ollama.chat(
    model="qwen2.5:0.5b",
    messages=[{"role": "user", "content": "Say hello."}],
)
print(reply["message"]["content"])
```

Later lessons ask for JSON with `"format": "json"`, let the model request a tool such as `lookup_price`, and read a Modelfile that starts with `FROM qwen2.5:0.5b`. The editor reads the Modelfile and does not create a model. Docker keeps the model in `/root/.ollama`. This machine has no NVIDIA GPU, so inference runs on the CPU. A benchmark divides `eval_count` by `eval_duration` in seconds to get tokens per second.

**L10-PROJECT:** Build a local conversational chatbot powered entirely by Ollama.

## **Level 11 — LangChain Fundamentals**

**Duration: 3 days | Difficulty: Intermediate**

| ID  | Topic                                  | Priority   |
| --- | -------------------------------------- | ---------- |
| 106 | LangChain architecture                 | CORE       |
| 107 | LangChain package ecosystem            | CORE       |
| 108 | LangChain Ollama integration           | HANDS-ON   |
| 109 | ChatOllama                             | CORE       |
| 110 | PromptTemplate                         | CORE       |
| 111 | ChatPromptTemplate                     | CORE       |
| 112 | MessagesPlaceholder                    | CORE       |
| 113 | SystemMessage, HumanMessage, AIMessage | CORE       |
| 114 | Output parsers                         | CORE       |
| 115 | StrOutputParser                        | HANDS-ON   |
| 116 | Structured output with Pydantic        | HANDS-ON   |
| 117 | LangChain Expression Language (LCEL)   | CORE       |
| 118 | RunnableSequence                       | CORE       |
| 119 | RunnableParallel                       | FAST-TRACK |
| 120 | RunnableLambda                         | FAST-TRACK |
| 121 | invoke, batch and stream               | CORE       |
| 122 | Asynchronous invocation                | FAST-TRACK |
| 123 | Tool definitions                       | CORE       |
| 124 | Tool binding                           | HANDS-ON   |
| 125 | Callbacks and tracing                  | ADVANCED   |

This course installs `langchain-core` and `langchain-ollama` in the lesson runner. On your own computer:

```bash
python -m pip install langchain-core langchain-ollama
```

### **Basic LangChain pipeline**

```python
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

llm = ChatOllama(model="qwen2.5:0.5b", temperature=0)

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful AI assistant."),
    ("human", "{question}")
])

chain = prompt | llm | StrOutputParser()

result = chain.invoke({
    "question": "What is artificial intelligence?"
})

print(result)
```

Lessons 106–125 follow the table above. The light stack answers with the practice model. Start the `ai` profile when the chain should call the real local model.

**L11-PROJECT:** Build a reusable LangChain question-answering pipeline with structured output.

## **Level 12 — Embedding Engineering**

**Duration: 2 days | Difficulty: Intermediate**

Use Sentence Transformers as the dedicated embedding engine, independently of Ollama.

**Selected embedding model:**

```plaintext
sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

| Specification           | Value                                      |
| ----------------------- | ------------------------------------------ |
| Framework               | Sentence Transformers                      |
| Embedding dimensions    | 384                                        |
| Language support        | Multilingual, 50+ languages                |
| Execution               | Local CPU or GPU                           |
| Model source            | Hugging Face                               |
| Maximum sequence length | 128 tokens by default                      |
| Primary purpose         | Semantic similarity and document retrieval |
| External inference API  | Not required after model download          |

| ID     | Topic                            | Priority   |
| ------ | -------------------------------- | ---------- |
| L12-01 | What are embeddings?             | CORE       |
| L12-02 | Dense vector representation      | CORE       |
| L12-03 | Semantic similarity              | CORE       |
| L12-04 | Cosine similarity                | CORE       |
| L12-05 | Euclidean distance               | FAST-TRACK |
| L12-06 | Sentence Transformers            | CORE       |
| L12-07 | Multilingual embedding models    | CORE       |
| L12-08 | Model loading                    | HANDS-ON   |
| L12-09 | Text-to-vector conversion        | HANDS-ON   |
| L12-10 | Query embeddings                 | CORE       |
| L12-11 | Document embeddings              | CORE       |
| L12-12 | Batch embedding                  | HANDS-ON   |
| L12-13 | Vector normalisation             | CORE       |
| L12-14 | Embedding model caching          | CORE       |
| L12-15 | Docker build-time model download | HANDS-ON   |
| L12-16 | Offline embedding inference      | HANDS-ON   |
| L12-17 | Embedding quality evaluation     | ADVANCED   |

### **Python implementation**

```bash
pip install sentence-transformers
```

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

texts = [
    "Bagaimana cara membuat aduan?",
    "How do I submit a complaint?",
    "Python is a programming language."
]

embeddings = model.encode(
    texts,
    normalize_embeddings=True
)

print(embeddings.shape)
```

Expected output:

```plaintext
(3, 384)
```

### **Docker build-time model download**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

ENV HF_HOME=/opt/huggingface
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Pre-download the embedding model at build time
RUN python -c "from sentence_transformers import SentenceTransformer; print('Downloading embedding model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'); SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'); print('Model download complete.')"

ENV HF_HUB_OFFLINE=1
ENV TRANSFORMERS_OFFLINE=1

COPY . .

CMD ["python", "main.py"]
```

This downloads the embedding model during Docker image creation rather than application startup. Internet access is required during the initial build.

Lessons 126–143 follow the table above, then the project. The lesson runner installs Sentence Transformers and loads `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Rebuild the runner after changing the model. On your own computer, install the library with `pip install sentence-transformers`.

**L12-PROJECT:** Build a multilingual semantic similarity engine supporting Malay and English.

## **Level 13 — Vector Database Engineering**

**Duration: 2 days | Difficulty: Intermediate**

| ID     | Topic                        | Priority |
| ------ | ---------------------------- | -------- |
| L13-01 | Vector database fundamentals | CORE     |
| L13-02 | Vector indexing              | CORE     |
| L13-03 | Similarity search            | CORE     |
| L13-04 | Top-K retrieval              | CORE     |
| L13-05 | Metadata storage             | CORE     |
| L13-06 | Metadata filtering           | CORE     |
| L13-07 | FAISS                        | HANDS-ON |
| L13-08 | ChromaDB                     | HANDS-ON |
| L13-09 | Qdrant                       | ADVANCED |
| L13-10 | Persistent vector storage    | CORE     |
| L13-11 | Add and update documents     | HANDS-ON |
| L13-12 | Delete documents             | HANDS-ON |
| L13-13 | Duplicate document detection | CORE     |
| L13-14 | HNSW indexing                | ADVANCED |
| L13-15 | Vector database performance  | ADVANCED |

### **Recommended learning sequence**

| Database | Purpose                                     |
| -------- | ------------------------------------------- |
| FAISS    | Learn vector search fundamentals            |
| ChromaDB | Build your first persistent RAG application |
| Qdrant   | Progress to server-based vector storage     |

Lessons 144–159 follow the table above, then the project. The lesson runner installs FAISS, ChromaDB and the Qdrant client. Qdrant runs in memory in the editor. Each run starts with an empty folder, so persist and reload a Chroma collection in the same program.

**L13-PROJECT:** Build a persistent semantic document search engine using ChromaDB.

## **Level 14 — RAG Engineering Fundamentals**

**Duration: 4 days | Difficulty: Intermediate**

| ID     | Topic                                       | Priority |
| ------ | ------------------------------------------- | -------- |
| L14-01 | Retrieval-Augmented Generation architecture | CORE     |
| L14-02 | Document ingestion                          | CORE     |
| L14-03 | PDF document loading                        | HANDS-ON |
| L14-04 | Word document loading                       | HANDS-ON |
| L14-05 | CSV document loading                        | HANDS-ON |
| L14-06 | Text document loading                       | HANDS-ON |
| L14-07 | Document preprocessing                      | CORE     |
| L14-08 | Text cleaning                               | CORE     |
| L14-09 | Text chunking                               | CORE     |
| L14-10 | Chunk size and overlap                      | CORE     |
| L14-11 | RecursiveCharacterTextSplitter              | HANDS-ON |
| L14-12 | Document metadata                           | CORE     |
| L14-13 | HuggingFaceEmbeddings                       | HANDS-ON |
| L14-14 | Vector store integration                    | HANDS-ON |
| L14-15 | Retriever configuration                     | CORE     |
| L14-16 | Context retrieval                           | CORE     |
| L14-17 | Context injection                           | CORE     |
| L14-18 | RAG prompt engineering                      | CORE     |
| L14-19 | Ollama answer generation                    | HANDS-ON |
| L14-20 | Source citations                            | CORE     |
| L14-21 | No-answer handling                          | CORE     |
| L14-22 | Document re-indexing                        | HANDS-ON |
| L14-23 | Conversation-aware retrieval                | ADVANCED |

### **RAG technology stack**

| Component           | Technology                            |
| ------------------- | ------------------------------------- |
| Generative LLM      | Ollama                                |
| LLM model           | Qwen3                                 |
| Orchestration       | LangChain                             |
| Embedding framework | Sentence Transformers                 |
| Embedding model     | paraphrase-multilingual-MiniLM-L12-v2 |
| Vector database     | ChromaDB                              |
| Document splitting  | LangChain Text Splitters              |
| API backend         | FastAPI                               |
| Deployment          | Docker Compose                        |

### **Installation**

```bash
pip install langchain
pip install langchain-ollama
pip install langchain-huggingface
pip install langchain-chroma
pip install langchain-text-splitters
pip install sentence-transformers
pip install pypdf
```

### **Embedding integration**

```python
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name=(
        "sentence-transformers/"
        "paraphrase-multilingual-MiniLM-L12-v2"
    ),
    model_kwargs={
        "device": "cpu"
    },
    encode_kwargs={
        "normalize_embeddings": True
    }
)
```

### **RAG processing flow**

```plaintext
DOCUMENT INGESTION

Documents
    -> Document Loader
    -> Text Cleaning
    -> Text Chunking
    -> Sentence Transformer Embeddings
    -> ChromaDB


QUESTION ANSWERING

User Question
    -> Sentence Transformer Embedding
    -> ChromaDB Similarity Search
    -> Retrieved Context
    -> LangChain Prompt
    -> Ollama LLM
    -> Answer + Source Citations
```

**Important:** The selected embedding model has a relatively short default sequence length of 128 tokens. Use token-aware chunking and test retrieval quality to avoid silently truncating important document content.

Lessons 160–183 follow the table above, then the project. The lesson runner installs pypdf, python-docx, LangChain text splitters, HuggingFace embeddings and Chroma. The chat model is `qwen2.5:0.5b` on the light stack, or the real local model when the `ai` profile is running. Sample PDF, Word, CSV and text files are written into the editor for each run.

**L14-PROJECT:** Build a multilingual PDF question-answering application with source citations and fully local inference.

## **Level 15 — Advanced RAG Engineering**

**Duration: 4 days | Difficulty: Intermediate to Advanced**

| ID     | Topic                            | Priority |
| ------ | -------------------------------- | -------- |
| L15-01 | Naive RAG limitations            | CORE     |
| L15-02 | Query rewriting                  | CORE     |
| L15-03 | Multi-query retrieval            | HANDS-ON |
| L15-04 | Query decomposition              | HANDS-ON |
| L15-05 | Step-back prompting              | ADVANCED |
| L15-06 | HyDE retrieval                   | ADVANCED |
| L15-07 | BM25 keyword retrieval           | CORE     |
| L15-08 | Hybrid search                    | HANDS-ON |
| L15-09 | Reciprocal Rank Fusion (RRF)     | HANDS-ON |
| L15-10 | Cross-encoder reranking          | HANDS-ON |
| L15-11 | Contextual compression           | ADVANCED |
| L15-12 | Maximum Marginal Relevance (MMR) | CORE     |
| L15-13 | Parent-child document retrieval  | ADVANCED |
| L15-14 | Semantic chunking                | ADVANCED |
| L15-15 | Metadata-aware retrieval         | HANDS-ON |
| L15-16 | Query routing                    | CORE     |
| L15-17 | Corrective RAG                   | ADVANCED |
| L15-18 | Adaptive RAG                     | ADVANCED |
| L15-19 | Self-RAG concepts                | ADVANCED |
| L15-20 | GraphRAG concepts                | OPTIONAL |
| L15-21 | Retrieval confidence thresholds  | CORE     |
| L15-22 | Context window optimisation      | CORE     |
| L15-23 | RAG evaluation                   | CORE     |

Lessons 184–207 follow the table above, then the project. The lesson runner installs `rank-bm25` and a cross-encoder. Sample `kb.txt` and `kb.csv` files are written into the editor for each run. Query rewriting, multi-query, decomposition, step-back and HyDE lessons use `qwen2.5:0.5b` on the light stack, or the real local model when the `ai` profile is running.

**L15-PROJECT:** Upgrade the basic RAG application with hybrid search, reranking, metadata filtering and retrieval quality evaluation.

## **Level 16 — LangGraph Fundamentals**

**Duration: 3 days | Difficulty: Intermediate**

| ID     | Topic                         | Priority   |
| ------ | ----------------------------- | ---------- |
| L16-01 | LangGraph architecture        | CORE       |
| L16-02 | LangChain vs LangGraph        | CORE       |
| L16-03 | Graph-based workflows         | CORE       |
| L16-04 | State management              | CORE       |
| L16-05 | TypedDict state               | CORE       |
| L16-06 | Pydantic state                | FAST-TRACK |
| L16-07 | StateGraph                    | CORE       |
| L16-08 | Nodes                         | CORE       |
| L16-09 | Edges                         | CORE       |
| L16-10 | START and END                 | CORE       |
| L16-11 | Conditional edges             | HANDS-ON   |
| L16-12 | Graph compilation             | HANDS-ON   |
| L16-13 | Graph invocation              | HANDS-ON   |
| L16-14 | State reducers                | CORE       |
| L16-15 | MessagesState                 | CORE       |
| L16-16 | Graph streaming               | HANDS-ON   |
| L16-17 | Checkpointing                 | CORE       |
| L16-18 | Thread IDs                    | CORE       |
| L16-19 | Short-term conversation state | HANDS-ON   |
| L16-20 | Human-in-the-loop interrupts  | HANDS-ON   |
| L16-21 | Subgraphs                     | ADVANCED   |
| L16-22 | Parallel node execution       | ADVANCED   |
| L16-23 | Error handling and retries    | CORE       |

### **Installation**

```bash
pip install langgraph
```

### **Basic LangGraph implementation**

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_ollama import ChatOllama

llm = ChatOllama(model="qwen3:4b")


class State(TypedDict):
    question: str
    answer: str


def generate_answer(state: State):
    response = llm.invoke(state["question"])

    return {
        "answer": response.content
    }


builder = StateGraph(State)

builder.add_node("generate", generate_answer)

builder.add_edge(START, "generate")
builder.add_edge("generate", END)

graph = builder.compile()

result = graph.invoke({
    "question": "What is LangGraph?"
})

print(result["answer"])
```

Lessons 208–231 follow the table above, then the project. The lesson runner installs LangGraph. The course chat model stays `qwen2.5:0.5b`. Lessons that call the model use the light stack practice model, or the real local model when the `ai` profile is running.

**L16-PROJECT:** Build a stateful AI workflow with conditional routing and conversation persistence.

## **Level 17 — AI Agents and Tool Calling**

**Duration: 3 days | Difficulty: Advanced**

| ID     | Topic                                | Priority |
| ------ | ------------------------------------ | -------- |
| L17-01 | AI agents vs deterministic workflows | CORE     |
| L17-02 | Agent execution lifecycle            | CORE     |
| L17-03 | Function calling                     | CORE     |
| L17-04 | Tool calling with Ollama             | HANDS-ON |
| L17-05 | LangChain `@tool` decorator          | HANDS-ON |
| L17-06 | Tool input validation                | CORE     |
| L17-07 | ToolNode                             | HANDS-ON |
| L17-08 | Conditional tool routing             | HANDS-ON |
| L17-09 | ReAct pattern                        | CORE     |
| L17-10 | Planning and execution               | ADVANCED |
| L17-11 | Database tools                       | HANDS-ON |
| L17-12 | REST API tools                       | HANDS-ON |
| L17-13 | RAG as an agent tool                 | HANDS-ON |
| L17-14 | Agent state management               | CORE     |
| L17-15 | Execution limits                     | CORE     |
| L17-16 | Human approval workflows             | CORE     |
| L17-17 | Supervisor pattern                   | ADVANCED |
| L17-18 | Multi-agent architecture             | ADVANCED |
| L17-19 | Agent handoffs                       | ADVANCED |
| L17-20 | Model Context Protocol (MCP)         | OPTIONAL |

**L17-PROJECT:** Build an AI assistant that can decide whether to answer directly, retrieve documents, call an API or request human approval.

Use read-only database tools initially and restrict all tool permissions to the minimum required.

Lessons 232–252 follow the table above, then the project. The course chat model stays `qwen2.5:0.5b`. Lessons that call the model use the light stack practice model, or the real local model when the `ai` profile is running. Database tools stay read-only. REST tools call only the practice API.

## **Level 18 — Agentic RAG with LangGraph**

**Duration: 3 days | Difficulty: Advanced**

| ID     | Topic                       | Priority |
| ------ | --------------------------- | -------- |
| L18-01 | Agentic RAG architecture    | CORE     |
| L18-02 | Question classification     | HANDS-ON |
| L18-03 | Retrieval decision node     | HANDS-ON |
| L18-04 | Document retrieval node     | HANDS-ON |
| L18-05 | Document relevance grading  | HANDS-ON |
| L18-06 | Query rewriting node        | HANDS-ON |
| L18-07 | Answer generation node      | HANDS-ON |
| L18-08 | Groundedness checking       | CORE     |
| L18-09 | Answer quality grading      | CORE     |
| L18-10 | Conditional retrieval loops | HANDS-ON |
| L18-11 | Maximum retry limits        | CORE     |
| L18-12 | Fallback strategies         | CORE     |
| L18-13 | Multiple knowledge bases    | ADVANCED |
| L18-14 | Adaptive retrieval routing  | ADVANCED |
| L18-15 | Human escalation            | HANDS-ON |
| L18-16 | Persistent graph state      | HANDS-ON |

### **Target workflow**

```plaintext
START
  |
Question Classification
  |
Retrieval Required?
  |
  +-- NO --> Direct LLM Response --> END
  |
  +-- YES
       |
       Retrieve Documents
       |
       Grade Relevance
       |
       +-- Insufficient --> Rewrite Query
       |                    |
       |                    Retrieve Again
       |                    (Limited Retries)
       |
       +-- Sufficient
            |
            Generate Answer
            |
            Verify Groundedness
            |
            +-- PASS --> Answer + Sources --> END
            |
            +-- FAIL --> Retry or Human Escalation
```

**L18-PROJECT:** Build a self-correcting multilingual RAG application using LangGraph, Ollama and Sentence Transformers.

Lessons 253–269 follow the table above, then the project. The course chat model stays `qwen2.5:0.5b`. The project retrieves with `paraphrase-multilingual-MiniLM-L12-v2`. Lessons that call the model use the light stack practice model, or the real local model when the `ai` profile is running.

## **Level 19 — AI Evaluation, Security and Observability**

**Duration: 2 days | Difficulty: Advanced**

| ID     | Topic                            | Priority   |
| ------ | -------------------------------- | ---------- |
| L19-01 | AI evaluation datasets           | CORE       |
| L19-02 | Retrieval Precision\@K           | CORE       |
| L19-03 | Retrieval Recall\@K              | CORE       |
| L19-04 | Mean Reciprocal Rank (MRR)       | FAST-TRACK |
| L19-05 | Answer relevance                 | CORE       |
| L19-06 | Faithfulness                     | CORE       |
| L19-07 | Context precision                | CORE       |
| L19-08 | Context recall                   | CORE       |
| L19-09 | RAGAS evaluation framework       | HANDS-ON   |
| L19-10 | LLM-as-a-judge limitations       | CORE       |
| L19-11 | Latency benchmarking             | HANDS-ON   |
| L19-12 | Token usage monitoring           | CORE       |
| L19-13 | LangSmith tracing                | OPTIONAL   |
| L19-14 | Langfuse observability           | OPTIONAL   |
| L19-15 | Prompt injection prevention      | CORE       |
| L19-16 | Sensitive information protection | CORE       |
| L19-17 | Document-level access control    | CORE       |
| L19-18 | Tool permission enforcement      | CORE       |
| L19-19 | Regression testing               | HANDS-ON   |
| L19-20 | Audit logging                    | CORE       |

**L19-PROJECT:** Create an automated evaluation suite for retrieval accuracy, answer quality, latency and security.

## **Level 20 — Production AI Application Engineering**

**Duration: 3 days | Difficulty: Advanced**

| ID     | Topic                            | Priority |
| ------ | -------------------------------- | -------- |
| L20-01 | FastAPI application architecture | CORE     |
| L20-02 | MVC or layered architecture      | CORE     |
| L20-03 | REST API endpoints               | HANDS-ON |
| L20-04 | Streaming API responses          | HANDS-ON |
| L20-05 | Server-Sent Events (SSE)         | HANDS-ON |
| L20-06 | HTML, CSS and JavaScript chatbot | HANDS-ON |
| L20-07 | Authentication                   | CORE     |
| L20-08 | Role-based access control        | CORE     |
| L20-09 | Document upload management       | HANDS-ON |
| L20-10 | Background document processing   | HANDS-ON |
| L20-11 | Docker Compose deployment        | HANDS-ON |
| L20-12 | Ollama model volume              | CORE     |
| L20-13 | Vector database volume           | CORE     |
| L20-14 | Prebuilt embedding model cache   | CORE     |
| L20-15 | Health checks                    | CORE     |
| L20-16 | Nginx reverse proxy              | HANDS-ON |
| L20-17 | HTTPS configuration              | CORE     |
| L20-18 | API rate limiting                | CORE     |
| L20-19 | Backup and restoration           | CORE     |
| L20-20 | Redis caching                    | ADVANCED |
| L20-21 | Concurrent user management       | ADVANCED |
| L20-22 | GPU deployment                   | ADVANCED |
| L20-23 | CI/CD pipeline                   | ADVANCED |

**L20-PROJECT:** Deploy a complete self-hosted AI knowledge management platform.

# **Final Capstone Project**

## **Enterprise Multilingual AI Knowledge Assistant**

**Project ID: CAPSTONE-01**

### **Technology stack**

| Layer                   | Technology                            |
| ----------------------- | ------------------------------------- |
| Programming language    | Python 3.11                           |
| Generative LLM engine   | Ollama                                |
| Generative model        | Qwen3                                 |
| Embedding engine        | Sentence Transformers                 |
| Embedding model         | paraphrase-multilingual-MiniLM-L12-v2 |
| Embedding dimensions    | 384                                   |
| LLM orchestration       | LangChain                             |
| Workflow orchestration  | LangGraph                             |
| Vector database         | ChromaDB                              |
| Backend                 | FastAPI                               |
| Frontend                | HTML, CSS, JavaScript                 |
| Architecture            | MVC / Service Layer                   |
| Application database    | PostgreSQL or SQLite                  |
| Containerisation        | Docker                                |
| Container orchestration | Docker Compose                        |
| Reverse proxy           | Nginx                                 |
| Evaluation              | RAGAS and pytest                      |

### **Recommended project structure**

```plaintext
ai-knowledge-assistant/
├── app/
│   ├── main.py
│   ├── config/
│   ├── models/
│   ├── controllers/
│   ├── services/
│   │   ├── llm_service.py
│   │   ├── embedding_service.py
│   │   ├── retrieval_service.py
│   │   └── document_service.py
│   ├── chains/
│   ├── graphs/
│   │   ├── state.py
│   │   ├── nodes.py
│   │   ├── edges.py
│   │   └── rag_graph.py
│   ├── tools/
│   ├── prompts/
│   ├── repositories/
│   ├── templates/
│   ├── static/
│   └── utils/
├── data/
│   ├── documents/
│   └── vectorstore/
├── evaluation/
├── tests/
├── logs/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

### **Mandatory capstone features**

| ID     | Feature                           |
| ------ | --------------------------------- |
| CAP-01 | Local Ollama LLM inference        |
| CAP-02 | Offline multilingual embeddings   |
| CAP-03 | PDF, Word, CSV and TXT ingestion  |
| CAP-04 | Persistent vector database        |
| CAP-05 | Semantic document search          |
| CAP-06 | Hybrid retrieval                  |
| CAP-07 | Document reranking                |
| CAP-08 | Source citations                  |
| CAP-09 | Conversation history              |
| CAP-10 | LangGraph conditional workflows   |
| CAP-11 | Automatic query rewriting         |
| CAP-12 | Document relevance grading        |
| CAP-13 | Groundedness verification         |
| CAP-14 | Controlled tool calling           |
| CAP-15 | Human-in-the-loop approval        |
| CAP-16 | Streaming chatbot interface       |
| CAP-17 | Authentication and access control |
| CAP-18 | AI evaluation module              |
| CAP-19 | Docker Compose deployment         |
| CAP-20 | Audit logging                     |

# **Fast-Track Schedule**

| Level     | Module                         | Days        | Target competency                       |
| --------- | ------------------------------ | ----------- | --------------------------------------- |
| 01        | Python Fundamentals            | 1           | Python programming                      |
| 02        | Control Flow                   | 1           | Decisions and loops                     |
| 03        | Data Structures                | 1           | Collections                             |
| 04        | Functions and Modules          | 1           | Reusable Python code                    |
| 05        | File and Error Handling        | 1           | Files and exceptions                    |
| 06        | Object-Oriented Programming    | 1           | Classes and objects                     |
| 07        | Practical Python Development   | 2           | Packages, data, APIs and tests          |
| 08        | Application Development        | 2           | Flask, SQLite and Docker                |
| 09        | LLM Fundamentals               | 2           | LLM understanding                       |
| 10        | Ollama                         | 3           | Local LLM development                   |
| 11        | LangChain                      | 3           | LLM application engineering             |
| 12        | Embeddings                     | 2           | Semantic representation                 |
| 13        | Vector Databases               | 2           | Semantic search                         |
| 14        | RAG Fundamentals               | 4           | RAG development                         |
| 15        | Advanced RAG                   | 4           | Retrieval optimisation                  |
| 16        | LangGraph                      | 3           | Stateful AI workflows                   |
| 17        | AI Agents                      | 3           | Tool-enabled AI applications            |
| 18        | Agentic RAG                    | 3           | Intelligent retrieval workflows         |
| 19        | Evaluation and Security        | 2           | AI quality assurance                    |
| 20        | Production Engineering         | 3           | AI application deployment               |
| **Total** | **20 levels**                  | **44 days** | **Practical AI engineering foundation** |

The 44-day schedule assumes approximately 3–4 hours of study and implementation per day. Levels 1–8 expand the original Python path to match this course. Allow additional time for the final capstone project.

## **Fast-track learning strategy**

Prioritise all **CORE** and **HANDS-ON** items. Complete the **FAST-TRACK** items at a conceptual level and defer **OPTIONAL** and **ADVANCED** items until your first working application is complete.

Your primary learning progression should be:

```plaintext
Python
  -> Flask
  -> LLM fundamentals
  -> Ollama
  -> LangChain
  -> Sentence Transformers
  -> Vector Database
  -> RAG
  -> Advanced RAG
  -> LangGraph
  -> AI Agents
  -> Agentic RAG
  -> Evaluation & Security
  -> Production Deployment
```

The objective is to become an **AI Application Engineer**, capable of developing, integrating, evaluating and deploying self-hosted AI systems without depending on commercial LLM APIs.

This roadmap deliberately excludes training LLMs from scratch, advanced mathematics, deep learning model development and fine-tuning as mandatory requirements, allowing you to focus on practical AI engineering.
