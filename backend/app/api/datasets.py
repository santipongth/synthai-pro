"""
Dataset API Routes

CRUD operations for datasets using the correct ORM model fields.
"""

import csv
import io
import json
import random
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.dataset import Dataset, DatasetStatus, GenerationQuality, GeneratedRecord, ReviewStatus
from app.schemas.common import ResponseBase

router = APIRouter()


# ─── Inline Pydantic Schemas ──────────────────────────────────────────────────

class DatasetCreateBody(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    target_record_count: int = Field(default=100, ge=1)
    quality_level: str = Field(default="medium")
    generation_config: Optional[dict] = None


class DatasetUpdateBody(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    target_record_count: Optional[int] = None
    quality_level: Optional[str] = None
    generation_config: Optional[dict] = None


def _serialize(d: Dataset) -> dict:
    return {
        "id": str(d.id),
        "name": d.name,
        "description": d.description,
        "status": d.status.value if hasattr(d.status, "value") else str(d.status),
        "target_record_count": d.target_record_count,
        "quality_level": d.quality_level.value if hasattr(d.quality_level, "value") else str(d.quality_level),
        "owner_id": str(d.owner_id),
        "workspace_id": str(d.workspace_id) if d.workspace_id else None,
        "generation_config": d.generation_config,
        "judge_config": getattr(d, "judge_config", None),
        "records_generated": d.records_generated,
        "records_approved": d.records_approved,
        "records_rejected": d.records_rejected,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "updated_at": d.updated_at.isoformat() if d.updated_at else None,
    }


# ─── Helpers shared by import / merge / split ─────────────────────────────────

def _infer_field_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "string"


def _infer_schema(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Lightweight JSON-schema-ish summary: per-field {types, nullable, examples}."""
    fields: Dict[str, Dict[str, Any]] = {}
    for row in records:
        if not isinstance(row, dict):
            continue
        for k, v in row.items():
            f = fields.setdefault(k, {"types": set(), "nullable": False, "examples": []})
            t = _infer_field_type(v)
            if t == "null":
                f["nullable"] = True
            else:
                f["types"].add(t)
                if len(f["examples"]) < 3 and v not in f["examples"]:
                    f["examples"].append(v)
    return {
        "type": "object",
        "properties": {
            k: {
                "type": sorted(v["types"]) if len(v["types"]) > 1 else (next(iter(v["types"])) if v["types"] else "string"),
                "nullable": v["nullable"],
                "examples": v["examples"],
            }
            for k, v in fields.items()
        },
        "field_count": len(fields),
        "record_count": len(records),
    }


def _parse_uploaded_records(filename: str, raw: bytes) -> List[Dict[str, Any]]:
    """Parse uploaded file content (csv / json / jsonl) into a list of dicts."""
    text = raw.decode("utf-8-sig", errors="replace")
    name = (filename or "").lower()

    if name.endswith(".jsonl") or name.endswith(".ndjson"):
        out: List[Dict[str, Any]] = []
        for i, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                raise HTTPException(400, f"JSONL parse error on line {i}: {e}")
            if not isinstance(row, dict):
                raise HTTPException(400, f"Line {i} is not a JSON object")
            out.append(row)
        return out

    if name.endswith(".json"):
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as e:
            raise HTTPException(400, f"JSON parse error: {e}")
        if isinstance(payload, dict) and isinstance(payload.get("records"), list):
            payload = payload["records"]
        if not isinstance(payload, list):
            raise HTTPException(400, "JSON must be an array of objects or {records:[...]}")
        return [r if isinstance(r, dict) else {"value": r} for r in payload]

    if name.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise HTTPException(400, "CSV has no header row")
        return [dict(row) for row in reader]

    raise HTTPException(400, "Unsupported file type — use .csv, .json, .jsonl, or .ndjson")


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.get("")
async def list_datasets(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List datasets owned by the current user (paginated)."""
    query = select(Dataset).where(
        (Dataset.owner_id == current_user.id) & (Dataset.deleted_at.is_(None))
    )

    if search:
        like = f"%{search}%"
        query = query.where(
            (Dataset.name.ilike(like)) | (Dataset.description.ilike(like))
        )

    count_result = await db.execute(
        select(func.count()).select_from(query.subquery())
    )
    total = count_result.scalar() or 0

    query = query.order_by(desc(Dataset.created_at)).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    datasets = result.scalars().all()

    return ResponseBase(
        success=True,
        message="ดึงรายการ Dataset สำเร็จ",
        data={
            "items": [_serialize(d) for d in datasets],
            "meta": {
                "total": total,
                "page": page,
                "size": size,
                "total_pages": max(1, (total + size - 1) // size),
                "has_next": page * size < total,
                "has_prev": page > 1,
            },
        },
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_dataset(
    body: DatasetCreateBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create a new dataset."""
    # Check for duplicate name
    existing = await db.execute(
        select(Dataset).where(
            (Dataset.name == body.name) & (Dataset.owner_id == current_user.id)
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="คุณมี Dataset ชื่อนี้อยู่แล้ว",
        )

    quality = GenerationQuality(body.quality_level) if body.quality_level in [q.value for q in GenerationQuality] else GenerationQuality.MEDIUM

    dataset = Dataset(
        name=body.name,
        description=body.description,
        status=DatasetStatus.DRAFT,
        target_record_count=body.target_record_count,
        quality_level=quality,
        owner_id=current_user.id,
        generation_config=body.generation_config or {},
    )
    db.add(dataset)
    await db.commit()
    await db.refresh(dataset)

    return ResponseBase(success=True, message="สร้าง Dataset สำเร็จ", data=_serialize(dataset))


@router.get("/{dataset_id}")
async def get_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get a single dataset by ID."""
    result = await db.execute(
        select(Dataset).where(
            (Dataset.id == dataset_id) & (Dataset.owner_id == current_user.id)
        )
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")

    return ResponseBase(success=True, message="ดึงข้อมูล Dataset สำเร็จ", data=_serialize(dataset))


@router.patch("/{dataset_id}")
async def update_dataset(
    dataset_id: UUID,
    body: DatasetUpdateBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Update a dataset."""
    result = await db.execute(
        select(Dataset).where(
            (Dataset.id == dataset_id) & (Dataset.owner_id == current_user.id)
        )
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")

    updates = body.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "status" and value:
            try:
                value = DatasetStatus(value)
            except ValueError:
                pass
        if field == "quality_level" and value:
            try:
                value = GenerationQuality(value)
            except ValueError:
                pass
        setattr(dataset, field, value)

    await db.commit()
    await db.refresh(dataset)

    return ResponseBase(success=True, message="อัปเดต Dataset สำเร็จ", data=_serialize(dataset))


@router.delete("/{dataset_id}")
async def delete_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Soft-delete a dataset (sets deleted_at timestamp)."""
    result = await db.execute(
        select(Dataset).where(
            (Dataset.id == dataset_id)
            & (Dataset.owner_id == current_user.id)
            & (Dataset.deleted_at.is_(None))
        )
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")

    dataset.deleted_at = datetime.utcnow()
    await db.commit()

    return ResponseBase(success=True, message="ลบ Dataset สำเร็จ", data={"deleted_id": str(dataset_id)})


@router.post("/{dataset_id}/restore")
async def restore_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Restore a soft-deleted dataset."""
    result = await db.execute(
        select(Dataset).where(
            (Dataset.id == dataset_id) & (Dataset.owner_id == current_user.id)
        )
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")
    if dataset.deleted_at is None:
        raise HTTPException(status_code=400, detail="Dataset ยังไม่ถูกลบ")

    dataset.deleted_at = None
    await db.commit()
    await db.refresh(dataset)

    return ResponseBase(success=True, message="กู้คืน Dataset สำเร็จ", data=_serialize(dataset))


@router.get("/{dataset_id}/records")
async def get_dataset_records(
    dataset_id: UUID,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get records for a dataset."""
    # Verify ownership
    ds_result = await db.execute(
        select(Dataset).where(
            (Dataset.id == dataset_id) & (Dataset.owner_id == current_user.id)
        )
    )
    if not ds_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")

    count_result = await db.execute(
        select(func.count()).where(GeneratedRecord.dataset_id == dataset_id)
    )
    total = count_result.scalar() or 0

    rec_result = await db.execute(
        select(GeneratedRecord)
        .where(GeneratedRecord.dataset_id == dataset_id)
        .order_by(desc(GeneratedRecord.created_at))
        .offset((page - 1) * size)
        .limit(size)
    )
    records = rec_result.scalars().all()

    return ResponseBase(
        success=True,
        message="ดึง records สำเร็จ",
        data={
            "items": [
                {
                    "id": str(r.id),
                    "dataset_id": str(r.dataset_id),
                    "data": r.data,
                    "raw_output": r.raw_output,
                    "quality_score": r.quality_score,
                    "confidence_score": r.confidence_score,
                    "review_status": r.review_status.value if hasattr(r.review_status, "value") else str(r.review_status),
                    "review_notes": r.review_notes,
                    "version": r.version,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in records
            ],
            "meta": {
                "total": total,
                "page": page,
                "size": size,
                "total_pages": max(1, (total + size - 1) // size),
            },
        },
    )


@router.patch("/{dataset_id}/records/bulk")
async def bulk_update_records(
    dataset_id: UUID,
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Bulk update record review status.

    Body: {
        "ids": ["uuid1", "uuid2", ...],  // or empty for all pending
        "action": "approve" | "reject" | "flag",
        "notes": "optional review notes"
    }
    """
    ids = body.get("ids", [])
    action = body.get("action", "")
    notes = body.get("notes")

    if action not in ["approve", "reject", "flag"]:
        raise HTTPException(status_code=400, detail="action ต้องเป็น approve, reject, หรือ flag")

    # Verify dataset ownership
    ds_result = await db.execute(
        select(Dataset).where(
            (Dataset.id == dataset_id) & (Dataset.owner_id == current_user.id)
        )
    )
    dataset = ds_result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")

    # Build query for records to update
    query = select(GeneratedRecord).where(GeneratedRecord.dataset_id == dataset_id)
    if ids:
        query = query.where(GeneratedRecord.id.in_([UUID(id) for id in ids]))
    else:
        # If no IDs specified, update all pending records
        query = query.where(GeneratedRecord.review_status == ReviewStatus.PENDING)

    result = await db.execute(query)
    records = result.scalars().all()

    if not records:
        raise HTTPException(status_code=404, detail="ไม่พบ records ที่ระบุ")

    # Map action to ReviewStatus
    status_map = {
        "approve": ReviewStatus.APPROVED,
        "reject": ReviewStatus.REJECTED,
        "flag": ReviewStatus.FLAGGED,
    }
    new_status = status_map[action]

    # Update all records
    updated_count = 0
    for record in records:
        record.review_status = new_status
        record.reviewed_by = current_user.id
        record.reviewed_at = datetime.utcnow()
        if notes:
            record.review_notes = notes
        updated_count += 1

    # Update dataset stats
    if action == "approve":
        dataset.records_approved = (dataset.records_approved or 0) + updated_count
    elif action == "reject":
        dataset.records_rejected = (dataset.records_rejected or 0) + updated_count

    await db.commit()

    return ResponseBase(
        success=True,
        message=f"อัปเดต {updated_count} records สำเร็จ",
        data={
            "updated_count": updated_count,
            "action": action,
            "dataset_id": str(dataset_id),
        }
    )


# ─── Dataset Import (T3 #9) ───────────────────────────────────────────────────


async def _load_owned(db: AsyncSession, dataset_id: UUID, user_id: UUID) -> Dataset:
    res = await db.execute(
        select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.owner_id == user_id,
            Dataset.deleted_at.is_(None),
        )
    )
    ds = res.scalar_one_or_none()
    if not ds:
        raise HTTPException(404, "ไม่พบ Dataset")
    return ds


@router.post("/{dataset_id}/records/import", status_code=status.HTTP_201_CREATED)
async def import_records(
    dataset_id: UUID,
    file: UploadFile = File(...),
    review_status: str = Form(default="approved"),
    infer_schema: bool = Form(default=True),
    max_records: Optional[int] = Form(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Import existing data (CSV / JSON / JSONL) into a dataset.

    Lets users seed or enrich a dataset with their own real records so they can
    run augmentation / dedup / bias against it. Imported records are marked as
    `approved` by default (real data — assumed trusted) and tagged
    `meta_data.source = "import"`.
    """
    dataset = await _load_owned(db, dataset_id, current_user.id)

    raw = await file.read()
    if not raw:
        raise HTTPException(400, "ไฟล์ว่างเปล่า")
    if len(raw) > 50 * 1024 * 1024:
        raise HTTPException(400, "ไฟล์ใหญ่เกิน 50 MB")

    rows = _parse_uploaded_records(file.filename or "", raw)
    if not rows:
        raise HTTPException(400, "ไม่พบ records ในไฟล์")
    if max_records and len(rows) > max_records:
        rows = rows[:max_records]

    try:
        rs = ReviewStatus(review_status.lower())
    except ValueError:
        rs = ReviewStatus.APPROVED

    schema = _infer_schema(rows) if infer_schema else None
    if schema:
        cfg = dict(dataset.generation_config or {})
        cfg["imported_schema"] = schema
        dataset.generation_config = cfg

    now = datetime.utcnow()
    inserted = 0
    for row in rows:
        rec = GeneratedRecord(
            dataset_id=dataset.id,
            data=row,
            review_status=rs,
            confidence_score=1.0,
            quality_score=None,
            reviewed_by=current_user.id if rs != ReviewStatus.PENDING else None,
            reviewed_at=now if rs != ReviewStatus.PENDING else None,
            meta_data={
                "source": "import",
                "filename": file.filename,
                "imported_at": now.isoformat(),
            },
        )
        db.add(rec)
        inserted += 1

    dataset.records_generated = (dataset.records_generated or 0) + inserted
    if rs == ReviewStatus.APPROVED:
        dataset.records_approved = (dataset.records_approved or 0) + inserted
    elif rs == ReviewStatus.REJECTED:
        dataset.records_rejected = (dataset.records_rejected or 0) + inserted

    await db.commit()

    return ResponseBase(
        success=True,
        message=f"นำเข้า {inserted} records สำเร็จ",
        data={
            "dataset_id": str(dataset.id),
            "imported_count": inserted,
            "review_status": rs.value,
            "schema": schema,
        },
    )


# ─── Dataset Merge / Split (T3 #10) ───────────────────────────────────────────


class DatasetMergeBody(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    source_dataset_ids: List[UUID] = Field(..., min_length=2, max_length=20)
    review_status_filter: Optional[str] = Field(default=None, description="If set, only copy records matching this review_status")
    deduplicate_on: Optional[str] = Field(
        default=None,
        description="Field name to deduplicate on (keeps first occurrence). If null, no dedup.",
    )


@router.post("/merge", status_code=status.HTTP_201_CREATED)
async def merge_datasets(
    body: DatasetMergeBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Merge N datasets into one new dataset. Schema fields are unioned."""
    sources = (await db.execute(
        select(Dataset).where(
            Dataset.id.in_(body.source_dataset_ids),
            Dataset.owner_id == current_user.id,
            Dataset.deleted_at.is_(None),
        )
    )).scalars().all()
    if len(sources) != len(set(body.source_dataset_ids)):
        raise HTTPException(404, "ไม่พบ Dataset ต้นทางบางรายการ")

    rec_q = select(GeneratedRecord).where(
        GeneratedRecord.dataset_id.in_([s.id for s in sources]),
        GeneratedRecord.deleted_at.is_(None),
    )
    if body.review_status_filter:
        rec_q = rec_q.where(GeneratedRecord.review_status == body.review_status_filter)
    rec_q = rec_q.order_by(GeneratedRecord.created_at.asc())
    source_records = (await db.execute(rec_q)).scalars().all()
    if not source_records:
        raise HTTPException(400, "ไม่มี records ในต้นทางที่ตรงตามเงื่อนไข")

    # Schema union for the merged dataset
    union_fields: Dict[str, set] = {}
    for r in source_records:
        for k, v in (r.data or {}).items():
            union_fields.setdefault(k, set()).add(_infer_field_type(v))
    merged_schema = {
        "type": "object",
        "properties": {
            k: {"type": sorted(t) if len(t) > 1 else next(iter(t))}
            for k, t in union_fields.items()
        },
    }

    new_ds = Dataset(
        name=body.name,
        description=body.description or f"Merged from {len(sources)} datasets",
        status=DatasetStatus.ACTIVE,
        target_record_count=len(source_records),
        quality_level=GenerationQuality.MEDIUM,
        owner_id=current_user.id,
        generation_config={
            "merged_from": [str(s.id) for s in sources],
            "merge_schema": merged_schema,
        },
    )
    db.add(new_ds)
    await db.flush()  # need new_ds.id

    seen: set = set()
    inserted = 0
    skipped_dups = 0
    for r in source_records:
        data = dict(r.data or {})
        if body.deduplicate_on:
            key = data.get(body.deduplicate_on)
            if key is not None:
                if key in seen:
                    skipped_dups += 1
                    continue
                seen.add(key)
        db.add(GeneratedRecord(
            dataset_id=new_ds.id,
            data=data,
            review_status=r.review_status,
            quality_score=r.quality_score,
            confidence_score=r.confidence_score,
            parent_record_id=r.id,
            meta_data={
                "source": "merge",
                "origin_dataset_id": str(r.dataset_id),
                "origin_record_id": str(r.id),
            },
        ))
        inserted += 1

    new_ds.records_generated = inserted
    await db.commit()
    await db.refresh(new_ds)

    return ResponseBase(
        success=True,
        message=f"รวม Dataset สำเร็จ ({inserted} records)",
        data={
            **_serialize(new_ds),
            "merged_count": inserted,
            "skipped_duplicates": skipped_dups,
            "source_count": len(sources),
        },
    )


class DatasetSplitBody(BaseModel):
    splits: Dict[str, float] = Field(
        ...,
        description="Split name → ratio. Must sum to 1.0. e.g. {'train':0.8,'val':0.1,'test':0.1}",
    )
    stratify_on: Optional[str] = Field(
        default=None,
        description="Field name to stratify on (keeps class proportions per split)",
    )
    seed: int = Field(default=42, description="Random seed for deterministic splits")
    review_status_filter: Optional[str] = None


@router.post("/{dataset_id}/split", status_code=status.HTTP_201_CREATED)
async def split_dataset(
    dataset_id: UUID,
    body: DatasetSplitBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Split a dataset into N child datasets by ratio + optional stratification."""
    if not body.splits:
        raise HTTPException(400, "ต้องระบุอย่างน้อย 1 split")
    total = sum(body.splits.values())
    if abs(total - 1.0) > 1e-6:
        raise HTTPException(400, f"sum of split ratios must be 1.0 (got {total})")
    for name, ratio in body.splits.items():
        if ratio <= 0:
            raise HTTPException(400, f"ratio for '{name}' must be > 0")

    parent = await _load_owned(db, dataset_id, current_user.id)

    rec_q = select(GeneratedRecord).where(
        GeneratedRecord.dataset_id == parent.id,
        GeneratedRecord.deleted_at.is_(None),
    )
    if body.review_status_filter:
        rec_q = rec_q.where(GeneratedRecord.review_status == body.review_status_filter)
    records = list((await db.execute(rec_q)).scalars().all())
    if not records:
        raise HTTPException(400, "ไม่มี records ที่จะแบ่ง")

    rng = random.Random(body.seed)

    def _partition(items: List[GeneratedRecord]) -> Dict[str, List[GeneratedRecord]]:
        items = items[:]
        rng.shuffle(items)
        n = len(items)
        out: Dict[str, List[GeneratedRecord]] = {}
        cursor = 0
        names = list(body.splits.keys())
        for i, name in enumerate(names):
            if i == len(names) - 1:
                out[name] = items[cursor:]  # remainder → last split
            else:
                take = int(round(n * body.splits[name]))
                out[name] = items[cursor:cursor + take]
                cursor += take
        return out

    if body.stratify_on:
        groups: Dict[Any, List[GeneratedRecord]] = {}
        for r in records:
            k = (r.data or {}).get(body.stratify_on, "__missing__")
            groups.setdefault(k, []).append(r)
        per_split: Dict[str, List[GeneratedRecord]] = {n: [] for n in body.splits}
        for grp_records in groups.values():
            grp_partitioned = _partition(grp_records)
            for n, recs in grp_partitioned.items():
                per_split[n].extend(recs)
    else:
        per_split = _partition(records)

    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    created: List[Dict[str, Any]] = []

    for split_name, split_records in per_split.items():
        child = Dataset(
            name=f"{parent.name} [{split_name}] {timestamp}",
            description=f"Split '{split_name}' from {parent.name} ({len(split_records)} records)",
            status=DatasetStatus.ACTIVE,
            target_record_count=len(split_records),
            quality_level=parent.quality_level,
            owner_id=current_user.id,
            workspace_id=parent.workspace_id,
            generation_config={
                "split_from": str(parent.id),
                "split_name": split_name,
                "split_ratio": body.splits[split_name],
                "stratified_on": body.stratify_on,
                "seed": body.seed,
            },
        )
        db.add(child)
        await db.flush()

        for r in split_records:
            db.add(GeneratedRecord(
                dataset_id=child.id,
                data=dict(r.data or {}),
                review_status=r.review_status,
                quality_score=r.quality_score,
                confidence_score=r.confidence_score,
                parent_record_id=r.id,
                meta_data={
                    "source": "split",
                    "split_name": split_name,
                    "origin_dataset_id": str(parent.id),
                    "origin_record_id": str(r.id),
                },
            ))
        child.records_generated = len(split_records)
        created.append({
            "split_name": split_name,
            "dataset_id": str(child.id),
            "name": child.name,
            "record_count": len(split_records),
        })

    await db.commit()

    return ResponseBase(
        success=True,
        message=f"แบ่ง Dataset เป็น {len(created)} ส่วนสำเร็จ",
        data={
            "parent_dataset_id": str(parent.id),
            "splits": created,
            "stratified_on": body.stratify_on,
            "total_records": len(records),
        },
    )


# ─── Per-dataset Judge Rubric (T3 #15) ────────────────────────────────────────


class JudgeDimensionBody(BaseModel):
    key: str = Field(..., min_length=1, max_length=64, description="Snake-case identifier")
    label: str = Field(..., min_length=1, max_length=128)
    weight: float = Field(..., ge=0.0, le=1.0)
    description: str = Field(..., min_length=1, max_length=2000)


class DatasetJudgeRubricBody(BaseModel):
    dimensions: List[JudgeDimensionBody] = Field(..., min_length=1, max_length=15)
    auto_approve_threshold: float = Field(default=0.90, ge=0.0, le=1.0)
    hitl_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    priority_threshold: float = Field(default=0.50, ge=0.0, le=1.0)


@router.put("/{dataset_id}/judge-config")
async def set_judge_config(
    dataset_id: UUID,
    body: DatasetJudgeRubricBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Set a per-dataset judge rubric (overrides workspace defaults).

    Custom dimensions and weights let users tune the Judge for the dataset's
    domain — e.g. 'medical accuracy' for healthcare data, 'legal citation' for
    legal docs. Weights must sum to 1.0.
    """
    weight_sum = sum(d.weight for d in body.dimensions)
    if abs(weight_sum - 1.0) > 1e-3:
        raise HTTPException(400, f"dimension weights must sum to 1.0 (got {round(weight_sum, 4)})")

    keys_seen = set()
    for d in body.dimensions:
        if d.key in keys_seen:
            raise HTTPException(400, f"duplicate dimension key '{d.key}'")
        keys_seen.add(d.key)

    if not (body.auto_approve_threshold >= body.hitl_threshold >= body.priority_threshold):
        raise HTTPException(400, "thresholds must be: auto_approve ≥ hitl ≥ priority")

    dataset = await _load_owned(db, dataset_id, current_user.id)
    dataset.judge_config = {
        "dimensions": [d.model_dump() for d in body.dimensions],
        "thresholds": {
            "auto_approve": body.auto_approve_threshold,
            "hitl_review": body.hitl_threshold,
            "priority_review": body.priority_threshold,
        },
        "updated_at": datetime.utcnow().isoformat(),
    }
    await db.commit()
    await db.refresh(dataset)

    return ResponseBase(
        success=True,
        message="บันทึก Judge rubric สำเร็จ",
        data=dataset.judge_config,
    )


@router.get("/{dataset_id}/judge-config")
async def get_judge_config(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Read the dataset's judge rubric (null if using workspace defaults)."""
    dataset = await _load_owned(db, dataset_id, current_user.id)
    return ResponseBase(
        success=True,
        message="ดึง Judge rubric สำเร็จ",
        data={"judge_config": dataset.judge_config},
    )


@router.delete("/{dataset_id}/judge-config")
async def clear_judge_config(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Clear the dataset's judge rubric — falls back to workspace defaults."""
    dataset = await _load_owned(db, dataset_id, current_user.id)
    dataset.judge_config = None
    await db.commit()
    return ResponseBase(success=True, message="ลบ Judge rubric สำเร็จ", data={"cleared": True}
    )
