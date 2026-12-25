import hashlib
import io
import json
import os
import threading
from pathlib import Path
from typing import Iterable

import chromadb
import httpx
from PIL import Image
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


class MultimodalRAG:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.model_name = os.getenv("EMBED_MODEL", "clip-ViT-B-32")
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.text_model = os.getenv("OLLAMA_TEXT_MODEL", "llama3.2:3b")
        self.vision_model = os.getenv("OLLAMA_VISION_MODEL", "llava")
        self._lock = threading.Lock()
        self.model = None
        self.client = chromadb.PersistentClient(path=str(self.data_dir / "chromadb"))
        self.collection = self.client.get_or_create_collection(
            name="knowledge",
            metadata={"hnsw:space": "cosine"},
        )

    def _ensure_model(self):
        if self.model is None:
            self.model = SentenceTransformer(self.model_name)
        return self.model

    def _doc_id(self, source: str, chunk: str) -> str:
        digest = hashlib.sha256(f"{source}:{chunk}".encode()).hexdigest()[:24]
        return digest

    def ingest_bytes(self, filename: str, content: bytes) -> dict:
        suffix = Path(filename).suffix.lower()
        if suffix == ".pdf":
            chunks = self._pdf_chunks(content)
        elif suffix in {".txt", ".md", ".csv", ".json"}:
            chunks = [content.decode("utf-8", errors="ignore")]
        elif suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
            chunks = [filename]
        else:
            raise ValueError(f"Unsupported file type: {suffix or 'unknown'}")

        if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
            stored = self.data_dir / "images" / filename
            stored.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(io.BytesIO(content)) as image:
                image.thumbnail((1600, 1600))
                image.convert("RGB").save(stored)
            embeddings = self._ensure_model().encode(Image.open(stored), convert_to_tensor=False)
            documents = [f"Image: {filename}"]
            metadatas = [{"source": filename, "type": "image", "path": str(stored)}]
        else:
            split_chunks = []
            for chunk in chunks:
                split_chunks.extend(self._split_text(chunk))
            chunks = split_chunks
            embeddings = self._ensure_model().encode(chunks, convert_to_tensor=False)
            documents = chunks
            metadatas = [{"source": filename, "type": "text", "path": ""} for _ in chunks]

        ids = [self._doc_id(filename, doc) for doc in documents]
        with self._lock:
            self.collection.upsert(
                ids=ids,
                embeddings=[embedding.tolist() for embedding in embeddings],
                documents=documents,
                metadatas=metadatas,
            )
        return {"filename": filename, "chunks": len(documents), "type": "image" if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"} else "text"}

    def _split_text(self, text: str, size: int = 900, overlap: int = 150) -> list[str]:
        words = text.split()
        chunks = []
        start = 0
        while start < len(words):
            chunk = " ".join(words[start:start + size])
            if chunk.strip():
                chunks.append(chunk)
            start += size - overlap
        return chunks or [text[:size]]

    def _pdf_chunks(self, content: bytes) -> list[str]:
        reader = PdfReader(io.BytesIO(content))
        pages = []
        for index, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(f"[Page {index}] {text}")
        return pages or ["The PDF contained no extractable text."]

    def retrieve(self, query: str, k: int = 5) -> list[dict]:
        embedding = self._ensure_model().encode(query, convert_to_tensor=False).tolist()
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=min(k, max(1, self.collection.count())),
            include=["documents", "metadatas", "distances"],
        )
        output = []
        for doc, metadata, distance in zip(
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        ):
            output.append({
                "text": doc,
                "source": metadata.get("source", "unknown"),
                "type": metadata.get("type", "text"),
                "path": metadata.get("path", ""),
                "score": round(1 - distance, 4),
            })
        return output

    async def answer(self, question: str, k: int = 5) -> dict:
        contexts = self.retrieve(question, k=k)
        image_paths = [item["path"] for item in contexts if item["type"] == "image" and item["path"]]

        context_text = "\n\n".join(
            f"[Source: {item['source']} | Relevance: {item['score']}]\n{item['text']}"
            for item in contexts
        )
        prompt = (
            "Answer only from the provided context. If the context is insufficient, "
            "say that it is insufficient. Cite source filenames in Markdown.\n\n"
            f"Context:\n{context_text}\n\nQuestion:\n{question}"
        )

        answer = await self._ollama_generate(prompt, image_paths)
        return {"answer": answer, "contexts": contexts}

    async def _ollama_generate(self, prompt: str, image_paths: Iterable[str]) -> str:
        images = []
        for path in list(image_paths)[:2]:
            try:
                images.append(__import__("base64").b64encode(Path(path).read_bytes()).decode())
            except OSError:
                pass

        model = self.vision_model if images else self.text_model
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.1},
        }
        if images:
            payload["images"] = images

        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(f"{self.ollama_url}/api/generate", json=payload)
                response.raise_for_status()
                return response.json().get("response", "").strip()
        except Exception as exc:
            return (
                "I could not reach the local Ollama model. "
                f"Retrieved context is available below. Error: {exc}"
            )

    def stats(self) -> dict:
        return {
            "documents": self.collection.count(),
            "embed_model": self.model_name,
            "text_model": self.text_model,
            "vision_model": self.vision_model,
            "data_dir": str(self.data_dir),
        }

    def reset(self) -> None:
        self.client.delete_collection("knowledge")
        self.collection = self.client.get_or_create_collection(
            name="knowledge",
            metadata={"hnsw:space": "cosine"},
        )
