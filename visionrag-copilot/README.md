# VisionRAG Copilot

A local-first multimodal RAG application for querying PDF, text, and image knowledge bases. It combines CLIP embeddings, ChromaDB retrieval, and Ollama-hosted text or vision models.

## Features

- PDF, text, Markdown, CSV, JSON, and image ingestion
- CLIP-based semantic retrieval across text and images
- Ollama text generation and optional LLaVA vision reasoning
- Source citations and similarity scores
- Lightweight evaluation endpoint for answer quality checks
- Persistent local vector database

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ollama serve
ollama pull llama3.2:3b
ollama pull llava
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`.

Without Ollama, ingestion and retrieval work, and the UI reports the Ollama connection error while still showing retrieved sources.

## API

- `GET /health`
- `GET /api/stats`
- `POST /api/ingest` with multipart files
- `POST /api/chat` with `{"question":"...", "k":5}`
- `POST /api/evaluate` with `{"question":"...", "reference":"...", "answer":"..."}`
- `POST /api/reset`

## Evaluation

The included evaluation is a lightweight token-overlap and citation check. Replace or extend it with RAGAS, LLM-as-a-Judge, recall@k, NDCG, hallucination checks, and human evaluation for production use.

## Project structure

```text
app/
  main.py       FastAPI routes
  rag.py        ingestion, embeddings, retrieval, generation
  evaluation.py baseline metrics
static/
  index.html    dashboard UI
tests/
  test_api.py   API smoke tests
```
