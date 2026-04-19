"""
RAG Pipeline Service — Document Processing and Retrieval.

Pipeline:
    1. Extract text from supported documents (pdf, docx, xlsx, txt, md, csv, json)
    2. Chunk with overlap (sentence-aware boundaries)
    3. Embed via OpenAI text-embedding-3-small (768-dim, normalized)
    4. Persist KnowledgeChunk rows with pgvector embeddings
    5. Retrieve via cosine-distance ANN search

Backed by KnowledgeSource + KnowledgeChunk in app.models.knowledge.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.knowledge import KnowledgeChunk, KnowledgeSource

logger = logging.getLogger(__name__)


EMBEDDING_DIMENSION = 768
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200


@dataclass
class Chunk:
    text: str
    index: int
    start_pos: int
    end_pos: int


@dataclass
class RetrievedChunk:
    """A chunk returned by semantic search."""
    chunk_id: uuid.UUID
    knowledge_source_id: uuid.UUID
    source_name: str
    content: str
    chunk_index: int
    score: float
    source_document: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class RAGPipelineService:
    """Document processing + vector search backed by pgvector."""

    EMBEDDING_DIMENSION = EMBEDDING_DIMENSION

    def __init__(
        self,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
        embedding_model: str = "text-embedding-3-small",
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_model = embedding_model

    # ─────────────────────────────────────────────────── ingestion ──

    async def process_source(
        self,
        source: KnowledgeSource,
        file_path: str,
        db: AsyncSession,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Extract → chunk → embed → persist KnowledgeChunks for one source.

        Returns a summary dict: chunk_count, char_count, processing_time_ms.
        """
        start = datetime.utcnow()
        c_size = chunk_size or source.chunk_size or self.chunk_size
        c_overlap = chunk_overlap or source.chunk_overlap or self.chunk_overlap

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        text = await self._extract_text(file_path)
        if not text.strip():
            raise ValueError("No extractable text in document")

        chunks = self._chunk_text(text, c_size, c_overlap)
        if not chunks:
            raise ValueError("Chunking produced no chunks")

        embeddings = await self._embed([c.text for c in chunks])

        # Replace any existing chunks for this source (idempotent reprocess)
        await db.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.knowledge_source_id == source.id
            )
        )

        document_name = os.path.basename(file_path)
        for chunk, embedding in zip(chunks, embeddings):
            db.add(
                KnowledgeChunk(
                    knowledge_source_id=source.id,
                    content=chunk.text,
                    content_hash=hashlib.sha256(chunk.text.encode("utf-8")).hexdigest(),
                    embedding=embedding.tolist(),
                    source_document=document_name,
                    chunk_index=chunk.index,
                    start_position=chunk.start_pos,
                    end_position=chunk.end_pos,
                    char_count=len(chunk.text),
                    token_count=max(1, len(chunk.text) // 4),  # rough estimate
                    meta_data={},
                )
            )

        elapsed_ms = (datetime.utcnow() - start).total_seconds() * 1000.0
        return {
            "chunk_count": len(chunks),
            "char_count": len(text),
            "processing_time_ms": round(elapsed_ms, 2),
        }

    # ─────────────────────────────────────────────────── retrieval ──

    async def search(
        self,
        query: str,
        db: AsyncSession,
        user_id: uuid.UUID,
        top_k: int = 5,
        source_ids: Optional[Sequence[uuid.UUID]] = None,
        min_score: float = 0.0,
    ) -> List[RetrievedChunk]:
        """Cosine-similarity search over the user's knowledge chunks."""
        query_embedding = (await self._embed([query]))[0]

        stmt = (
            select(
                KnowledgeChunk,
                KnowledgeSource.name,
                KnowledgeChunk.embedding.cosine_distance(query_embedding.tolist()).label(
                    "distance"
                ),
            )
            .join(
                KnowledgeSource,
                KnowledgeSource.id == KnowledgeChunk.knowledge_source_id,
            )
            .where(KnowledgeSource.created_by == user_id)
            .where(KnowledgeSource.deleted_at.is_(None))
            .order_by("distance")
            .limit(top_k)
        )

        if source_ids:
            stmt = stmt.where(KnowledgeChunk.knowledge_source_id.in_(list(source_ids)))

        result = await db.execute(stmt)
        rows = result.all()

        retrieved: List[RetrievedChunk] = []
        for chunk, source_name, distance in rows:
            score = max(0.0, 1.0 - float(distance))
            if score < min_score:
                continue
            retrieved.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    knowledge_source_id=chunk.knowledge_source_id,
                    source_name=source_name,
                    content=chunk.content,
                    chunk_index=chunk.chunk_index,
                    score=round(score, 4),
                    source_document=chunk.source_document,
                    metadata=chunk.meta_data or {},
                )
            )
        return retrieved

    async def build_context_string(
        self,
        chunks: List[RetrievedChunk],
        max_chars: int = 8000,
    ) -> str:
        """Render retrieved chunks as a context block for the LLM."""
        parts: List[str] = []
        used = 0
        for c in chunks:
            header = f"[Source: {c.source_name}"
            if c.source_document:
                header += f" / {c.source_document}"
            header += f" / chunk {c.chunk_index}]"
            block = f"{header}\n{c.content}"
            if used + len(block) > max_chars:
                break
            parts.append(block)
            used += len(block)
        return "\n\n".join(parts)

    # ─────────────────────────────────────────────────── extraction ──

    async def _extract_text(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            return await self._extract_pdf(file_path)
        if ext == ".docx":
            return await self._extract_docx(file_path)
        if ext == ".xlsx":
            return await self._extract_xlsx(file_path)
        if ext in {".txt", ".md", ".csv", ".json"}:
            return await self._extract_txt(file_path)
        raise ValueError(f"Unsupported file format: {ext}")

    async def _extract_pdf(self, file_path: str) -> str:
        import PyPDF2

        def _read() -> str:
            parts: List[str] = []
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for i, page in enumerate(reader.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        parts.append(f"[Page {i + 1}]\n{text}")
            return "\n\n".join(parts)

        return await asyncio.get_event_loop().run_in_executor(None, _read)

    async def _extract_docx(self, file_path: str) -> str:
        from docx import Document as DocxDocument

        def _read() -> str:
            doc = DocxDocument(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        paragraphs.append(" | ".join(cells))
            return "\n\n".join(paragraphs)

        return await asyncio.get_event_loop().run_in_executor(None, _read)

    async def _extract_xlsx(self, file_path: str) -> str:
        from openpyxl import load_workbook

        def _read() -> str:
            wb = load_workbook(file_path, data_only=True)
            sheets: List[str] = []
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                lines = [f"Sheet: {sheet_name}"]
                for row in sheet.iter_rows(values_only=True):
                    values = [str(c) for c in row if c is not None]
                    if values:
                        lines.append(" | ".join(values))
                sheets.append("\n".join(lines))
            return "\n\n".join(sheets)

        return await asyncio.get_event_loop().run_in_executor(None, _read)

    async def _extract_txt(self, file_path: str) -> str:
        def _read() -> str:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    return f.read()
            except UnicodeDecodeError:
                with open(file_path, "r", encoding="latin-1") as f:
                    return f.read()

        return await asyncio.get_event_loop().run_in_executor(None, _read)

    # ─────────────────────────────────────────────────── chunking ──

    def _chunk_text(self, text: str, chunk_size: int, chunk_overlap: int) -> List[Chunk]:
        if not text:
            return []

        chunks: List[Chunk] = []
        start = 0
        index = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Sentence-aware boundary in the last 100 chars
            if end < len(text):
                window_start = max(end - 100, start)
                for i in range(end - 1, window_start, -1):
                    if text[i] in ".!?\n":
                        end = i + 1
                        break

            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    Chunk(
                        text=piece,
                        index=index,
                        start_pos=start,
                        end_pos=end,
                    )
                )
                index += 1

            next_start = end - chunk_overlap
            if next_start <= start:
                next_start = end
            start = next_start

        return chunks

    # ─────────────────────────────────────────────────── embedding ──

    async def _embed(self, texts: List[str]) -> List[np.ndarray]:
        """Return one normalized 768-dim vector per input text."""
        if settings.openai_api_key:
            try:
                return await self._embed_openai(texts)
            except Exception as exc:  # pragma: no cover - upstream API
                logger.error("OpenAI embedding failed, falling back: %s", exc)
        return self._embed_placeholder(texts)

    async def _embed_openai(self, texts: List[str]) -> List[np.ndarray]:
        import openai

        client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        embeddings: List[np.ndarray] = []
        batch_size = 100

        for i in range(0, len(texts), batch_size):
            batch = [t.replace("\n", " ") for t in texts[i : i + batch_size]]
            resp = await client.embeddings.create(
                input=batch,
                model=self.embedding_model,
                dimensions=self.EMBEDDING_DIMENSION,
            )
            for item in resp.data:
                vec = np.array(item.embedding, dtype=np.float32)
                norm = np.linalg.norm(vec)
                if norm > 0:
                    vec = vec / norm
                embeddings.append(vec)
        return embeddings

    def _embed_placeholder(self, texts: List[str]) -> List[np.ndarray]:
        """Deterministic fallback — only useful for dev without an API key."""
        out: List[np.ndarray] = []
        for text in texts:
            seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)
            rng = np.random.default_rng(seed)
            vec = rng.standard_normal(self.EMBEDDING_DIMENSION).astype(np.float32)
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            out.append(vec)
        return out

    # ─────────────────────────────────────────────────── deletion ──

    async def delete_source_chunks(
        self,
        source_id: uuid.UUID,
        db: AsyncSession,
    ) -> int:
        result = await db.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.knowledge_source_id == source_id
            )
        )
        return result.rowcount or 0
