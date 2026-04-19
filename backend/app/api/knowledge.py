"""
Knowledge Base API Routes.

Handles file upload, document processing (chunking + embedding), semantic
search, and deletion for the RAG knowledge base.
"""

import os
import uuid
from datetime import datetime
from typing import Any, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.knowledge import KnowledgeChunk, KnowledgeSource
from app.models.user import User
from app.schemas.common import PaginationParams, ResponseBase
from app.schemas.knowledge import (
    KnowledgeChunkResponse,
    KnowledgeProcessRequest,
    KnowledgeProcessResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSearchResult,
    KnowledgeSourceListResponse,
    KnowledgeSourceResponse,
)
from app.services.knowledge_processor import KnowledgeProcessorService

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md", ".json", ".csv", ".xlsx"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


def _ext(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def _validate_file(file: UploadFile) -> None:
    ext = _ext(file.filename or "")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"ไฟล์ประเภท {ext or '(unknown)'} ไม่รองรับ กรุณาใช้: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )


@router.post(
    "/upload",
    response_model=ResponseBase[KnowledgeSourceResponse],
    status_code=status.HTTP_201_CREATED,
)
async def upload_knowledge(
    file: UploadFile = File(..., description="ไฟล์ที่ต้องการอัปโหลด"),
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    chunk_size: int = Form(1000, ge=100, le=10000),
    chunk_overlap: int = Form(200, ge=0, le=1000),
    embedding_model: str = Form("text-embedding-3-small"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """อัปโหลดไฟล์เข้าสู่ Knowledge Base. รองรับ PDF / DOCX / XLSX / TXT / MD / JSON / CSV (≤ 50 MB)."""
    _validate_file(file)

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"ไฟล์มีขนาดใหญ่เกินไป (สูงสุด {MAX_FILE_SIZE // (1024 * 1024)} MB)",
        )

    upload_dir = os.path.join(settings.upload_storage_path, "knowledge", str(current_user.id))
    os.makedirs(upload_dir, exist_ok=True)

    file_ext = _ext(file.filename or "")
    safe_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(upload_dir, safe_filename)

    try:
        with open(file_path, "wb") as f:
            f.write(content)
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ไม่สามารถบันทึกไฟล์ได้: {exc}",
        )

    source = KnowledgeSource(
        name=name or (file.filename or safe_filename),
        description=description,
        source_type="documents",
        source_config={
            "original_filename": file.filename,
            "stored_filename": safe_filename,
            "file_path": file_path,
            "file_type": file_ext.lstrip("."),
            "file_size": len(content),
        },
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        embedding_model=embedding_model,
        processing_status="pending",
        total_size_bytes=len(content),
        total_documents=1,
        created_by=current_user.id,
    )
    db.add(source)
    await db.commit()
    await db.refresh(source)

    return ResponseBase(
        success=True,
        message="อัปโหลดไฟล์สำเร็จ กรุณาประมวลผลเอกสาร",
        data=KnowledgeSourceResponse.model_validate(source),
    )


@router.post(
    "/process/{source_id}",
    response_model=ResponseBase[KnowledgeProcessResponse],
)
async def process_knowledge(
    source_id: uuid.UUID,
    process_config: Optional[KnowledgeProcessRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """ประมวลผลเอกสาร: สกัดข้อความ → แบ่ง chunks → สร้าง embeddings → เก็บ vectors."""
    source = await _get_owned_source(db, source_id, current_user.id)

    if source.processing_status == "processing":
        raise HTTPException(status.HTTP_409_CONFLICT, "เอกสารกำลังถูกประมวลผลอยู่")

    file_path = (source.source_config or {}).get("file_path")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ไม่พบไฟล์เอกสาร")

    cfg = process_config or KnowledgeProcessRequest()
    embedding_model = cfg.embedding_model or source.embedding_model

    source.processing_status = "processing"
    await db.commit()

    try:
        processor = KnowledgeProcessorService(
            chunk_size=cfg.chunk_size or source.chunk_size,
            chunk_overlap=cfg.chunk_overlap or source.chunk_overlap,
            embedding_model=embedding_model,
        )
        summary = await processor.process_source(
            source=source,
            file_path=file_path,
            db=db,
            chunk_size=cfg.chunk_size,
            chunk_overlap=cfg.chunk_overlap,
        )

        source.processing_status = "completed"
        source.total_chunks = summary["chunk_count"]
        source.embedding_model = embedding_model
        source.last_processed_at = datetime.utcnow()
        if cfg.chunk_size:
            source.chunk_size = cfg.chunk_size
        if cfg.chunk_overlap is not None:
            source.chunk_overlap = cfg.chunk_overlap

        await db.commit()
        await db.refresh(source)

        return ResponseBase(
            success=True,
            message="ประมวลผลเอกสารสำเร็จ",
            data=KnowledgeProcessResponse(
                source_id=source.id,
                status="completed",
                chunk_count=summary["chunk_count"],
                char_count=summary["char_count"],
                processed_at=source.last_processed_at,
                embedding_model=embedding_model,
                processing_time_ms=summary["processing_time_ms"],
            ),
        )

    except Exception as exc:
        source.processing_status = "error"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการประมวลผล: {exc}",
        )


@router.get("", response_model=ResponseBase[KnowledgeSourceListResponse])
async def list_knowledge_sources(
    pagination: PaginationParams = Depends(),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    base = select(KnowledgeSource).where(
        KnowledgeSource.created_by == current_user.id,
        KnowledgeSource.deleted_at.is_(None),
    )
    if status_filter:
        base = base.where(KnowledgeSource.processing_status == status_filter)

    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar() or 0

    page = max(1, pagination.page)
    page_size = max(1, pagination.page_size)
    rows = (
        await db.execute(
            base.order_by(desc(KnowledgeSource.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    return ResponseBase(
        success=True,
        message="ดึงรายการ Knowledge Sources สำเร็จ",
        data=KnowledgeSourceListResponse(
            items=[KnowledgeSourceResponse.model_validate(s) for s in rows],
            total=total,
            page=page,
            page_size=page_size,
            pages=(total + page_size - 1) // page_size,
        ),
    )


@router.get("/{source_id}", response_model=ResponseBase[KnowledgeSourceResponse])
async def get_knowledge_source(
    source_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    source = await _get_owned_source(db, source_id, current_user.id)
    return ResponseBase(
        success=True,
        message="ดึงข้อมูล Knowledge Source สำเร็จ",
        data=KnowledgeSourceResponse.model_validate(source),
    )


@router.get(
    "/{source_id}/chunks",
    response_model=ResponseBase[List[KnowledgeChunkResponse]],
)
async def get_knowledge_chunks(
    source_id: uuid.UUID,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    await _get_owned_source(db, source_id, current_user.id)

    rows = (
        await db.execute(
            select(KnowledgeChunk)
            .where(KnowledgeChunk.knowledge_source_id == source_id)
            .order_by(KnowledgeChunk.chunk_index)
            .offset(offset)
            .limit(limit)
        )
    ).scalars().all()

    return ResponseBase(
        success=True,
        message="ดึงรายการ chunks สำเร็จ",
        data=[KnowledgeChunkResponse.model_validate(c) for c in rows],
    )


@router.post("/search", response_model=ResponseBase[KnowledgeSearchResponse])
async def search_knowledge(
    request: KnowledgeSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Semantic search across the user's knowledge chunks (cosine similarity)."""
    try:
        processor = KnowledgeProcessorService()
        results = await processor.search(
            query=request.query,
            db=db,
            user_id=current_user.id,
            top_k=request.top_k,
            source_ids=request.source_ids,
            min_score=request.min_score,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการค้นหา: {exc}",
        )

    return ResponseBase(
        success=True,
        message="ค้นหาสำเร็จ",
        data=KnowledgeSearchResponse(
            query=request.query,
            results=[
                KnowledgeSearchResult(
                    chunk_id=r.chunk_id,
                    knowledge_source_id=r.knowledge_source_id,
                    source_name=r.source_name,
                    content=r.content,
                    chunk_index=r.chunk_index,
                    score=r.score,
                    source_document=r.source_document,
                    metadata=r.metadata,
                )
                for r in results
            ],
            total_results=len(results),
        ),
    )


@router.delete("/{source_id}", response_model=ResponseBase[dict])
async def delete_knowledge_source(
    source_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    source = await _get_owned_source(db, source_id, current_user.id)

    file_path = (source.source_config or {}).get("file_path")
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass  # Best-effort; DB delete still proceeds

    await db.delete(source)  # cascades to KnowledgeChunk via relationship
    await db.commit()

    return ResponseBase(
        success=True,
        message="ลบ Knowledge Source สำเร็จ",
        data={"deleted_id": str(source_id)},
    )


# ─────────────────────────────────────────────────── helpers ──


async def _get_owned_source(
    db: AsyncSession, source_id: uuid.UUID, user_id: uuid.UUID
) -> KnowledgeSource:
    result = await db.execute(
        select(KnowledgeSource).where(
            KnowledgeSource.id == source_id,
            KnowledgeSource.created_by == user_id,
            KnowledgeSource.deleted_at.is_(None),
        )
    )
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบ Knowledge Source หรือคุณไม่มีสิทธิ์เข้าถึง",
        )
    return source
