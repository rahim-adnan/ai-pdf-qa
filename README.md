# AI PDF Q&A: RAG Application

A full-stack AI application that lets you upload any PDF and ask questions about it in natural language. Built with Flask, React, LangChain, PostgreSQL with pgvector, FastEmbed, and Groq.

Live demo: [ai-pdf-qa.vercel.app](https://ai-pdf-qa.vercel.app)

---

## What it does

1. Upload a PDF document
2. The app splits it into chunks, turns each chunk into an embedding, and stores both in PostgreSQL (pgvector)
3. Each PDF gets its own document id, so documents never mix
4. Ask any question about the document in plain English
5. The database finds the most relevant chunks for that document and sends them to an LLM via Groq
6. Get a context-aware answer, and the question and answer are saved to chat history

Because everything is stored in a database, uploaded documents survive server restarts.

---

## How it works: RAG (Retrieval Augmented Generation)

```
Upload:   PDF → Split into chunks → Embed each chunk → Save to PostgreSQL (pgvector)

Question: Question → Embed → Find closest chunks for this document → LLM → Answer → Save to chat history
```

- **Embeddings**: text is converted to 384 numbers that represent meaning, using `all-MiniLM-L6-v2` running locally through FastEmbed
- **pgvector**: a PostgreSQL extension that stores the embeddings and finds the most similar chunks with cosine distance (`<=>`)
- **Groq + GPT-OSS 20B**: a fast LLM that writes the final answer using only the retrieved context

---

## Database design

Three tables, linked by foreign keys:

| Table | Stores | Key columns |
|---|---|---|
| `documents` | one row per uploaded PDF | `id` (primary key), `filename`, `uploaded_at` |
| `chunks` | text pieces with their embeddings | `document_id` (foreign key), `chunk_index`, `content`, `embedding vector(384)` |
| `chat_history` | questions and answers | `document_id` (foreign key), `question`, `answer`, `asked_at` |

- `ON DELETE CASCADE` removes a document's chunks and chat history automatically when the document is deleted
- Row Level Security is enabled on all tables, so the public Supabase API is locked and only the backend can access the data
- All queries use parameterized values (`%s`) to prevent SQL injection

Similarity search, the part that replaced FAISS:

```sql
SELECT content
FROM chunks
WHERE document_id = %s
ORDER BY embedding <=> %s
LIMIT 4;
```

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Axios |
| Backend | Python, Flask, Flask-CORS |
| Database | PostgreSQL on Supabase, pgvector |
| Database driver | psycopg 3 |
| LLM | Groq API (openai/gpt-oss-20b) |
| Embeddings | `all-MiniLM-L6-v2` via FastEmbed (runs locally, no API key) |
| PDF parsing | pypdf |
| LLM framework | LangChain, LangChain-Groq |
| Hosting | Vercel (frontend), Render (backend) |

---

## Project structure

```
ai_pdf_qa/
├── backend/
│   ├── app.py              # Flask API: health, upload_pdf, ask_question
│   ├── pdf_processor.py    # Reads PDF and splits into chunks
│   ├── qa_engine.py        # Embeddings, retrieval and LLM chain
│   └── db.py               # PostgreSQL and pgvector queries
├── frontend/
│   ├── src/
│   │   ├── App.js          # React UI
│   │   └── index.js        # Entry point
│   └── public/
│       └── index.html
├── .env                    # API keys and database URL (not committed to Git)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Getting started

### Prerequisites

- Python 3.11+
- Node.js 18+
- A free [Groq API key](https://console.groq.com)
- A free [Supabase](https://supabase.com) project

### 1. Clone the repository

```bash
git clone https://github.com/rahim-adnan/ai-pdf-qa.git
cd ai-pdf-qa
```

### 2. Set up the database

In your Supabase project, open the SQL Editor and run:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
  id SERIAL PRIMARY KEY,
  filename TEXT NOT NULL,
  uploaded_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE chunks (
  id SERIAL PRIMARY KEY,
  document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  chunk_index INTEGER NOT NULL,
  content TEXT NOT NULL,
  embedding vector(384)
);

CREATE TABLE chat_history (
  id SERIAL PRIMARY KEY,
  document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  question TEXT NOT NULL,
  answer TEXT NOT NULL,
  asked_at TIMESTAMPTZ DEFAULT NOW()
);
```

### 3. Set up the backend

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
```

### 4. Set up environment variables

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=postgresql://postgres.your_project_id:your_password@your_pooler_host:5432/postgres
```

Get the `DATABASE_URL` from Supabase: **Connect → Direct → Session pooler**. If your password contains special characters such as `@` or `#`, URL-encode them (for example `@` becomes `%40`).

### 5. Run the backend

```bash
python backend/app.py
```

You should see `Running on http://127.0.0.1:5000`. The embedding model (about 90 MB) downloads on first use.

### 6. Run the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm start
```

Open [http://localhost:3000](http://localhost:3000) in your browser. For local testing, set `API_BASE` in `frontend/src/App.js` to `http://127.0.0.1:5000`.

---

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks that the backend is running |
| POST | `/upload_pdf` | Uploads a PDF, saves its chunks and embeddings, returns a `document_id` |
| POST | `/ask_question` | Takes a `question` and `document_id`, returns an answer and saves it to chat history |

### Example request: ask a question

```bash
curl -X POST http://127.0.0.1:5000/ask_question \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main topic of this document?", "document_id": 1}'
```

---

## Requirements

```
flask
flask-cors
pypdf
langchain
langchain-groq
langchain-community
langchain-text-splitters
python-dotenv
psycopg[binary]
pgvector
numpy
fastembed
```

---

## Why PostgreSQL with pgvector instead of FAISS

The first version stored embeddings in FAISS, in memory. That had three problems:

- Every server restart wiped all uploaded documents
- All users shared one index, so documents could mix
- Text and embeddings were stored separately from any other app data

Moving to PostgreSQL with pgvector solved all three. Documents persist, each search is limited to one `document_id`, and chunks, embeddings and chat history live together in one relational database.

---

## Key concepts demonstrated

- **RAG (Retrieval Augmented Generation)**: the core AI pattern used in production systems
- **Vector embeddings**: converting text to numerical representations of meaning
- **Semantic search in SQL**: cosine similarity with pgvector inside PostgreSQL
- **Relational database design**: primary keys, foreign keys, and cascading deletes
- **Secure database access**: parameterized queries, Row Level Security, secrets kept in environment variables
- **LLM integration**: connecting to a large language model via API
- **REST API design**: Flask endpoints with error handling
- **React frontend**: stateful UI with loading states and error handling

---

## License

MIT