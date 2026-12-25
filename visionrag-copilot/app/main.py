from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.evaluation import evaluate_answer
from app.rag import MultimodalRAG

app = FastAPI(
    title="VisionRAG Copilot",
    version="0.1.0",
    description="Retrieval-augmented generation across text and image knowledge.",
)
rag = MultimodalRAG()
STATIC_DIR = Path(__file__).parent.parent / "static"


class ChatRequest(BaseModel):
    question: str
    k: int = 5


class EvaluationRequest(BaseModel):
    question: str
    reference: str
    answer: str


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/stats")
async def stats():
    return rag.stats()


@app.post("/api/ingest")
async def ingest(files: list[UploadFile] = File(...)):
    results = []
    for upload in files:
        content = await upload.read()
        if not content:
            continue
        try:
            results.append(rag.ingest_bytes(upload.filename or "unnamed", content))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ingested": results}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    return await rag.answer(request.question, k=max(1, min(request.k, 10)))


@app.post("/api/evaluate")
async def evaluate(request: EvaluationRequest):
    return evaluate_answer(request.question, request.reference, request.answer)


@app.post("/api/reset")
async def reset():
    rag.reset()
    return {"status": "reset"}
