"""
PII Detection & Redaction API Routes.

Scans dataset records for personally identifiable information (emails,
phone numbers, credit cards, SSNs, Thai national IDs, IPs, IBANs, etc.)
and optionally redacts them in-place. Self-contained — no spaCy / presidio
dependency.
"""

from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.dataset import Dataset, GeneratedRecord
from app.models.user import User
from app.schemas.common import ResponseBase
from app.services.pii_detector import (
    PIIDetectorService,
    PIIEntityType,
)

router = APIRouter()


# ─────────────────────────────────────────────────── request / response schemas ──


class PIIScanRequest(BaseModel):
    enabled_entities: Optional[List[str]] = Field(
        default=None,
        description="Subset of entity types to scan for. Defaults to all.",
    )
    review_status: Optional[str] = Field(
        default=None,
        description="Filter records by review_status (e.g. 'approved').",
    )
    max_records: Optional[int] = Field(default=None, ge=1, le=100000)
    max_findings: Optional[int] = Field(
        default=500,
        ge=1,
        le=10000,
        description="Cap on detailed findings returned (counts are still complete).",
    )


class PIIRedactRequest(BaseModel):
    enabled_entities: Optional[List[str]] = Field(default=None)
    review_status: Optional[str] = Field(default=None)
    max_records: Optional[int] = Field(default=None, ge=1, le=100000)
    replacement: Optional[str] = Field(
        default=None,
        description="Replacement template, e.g. '[REDACTED:{type}]'. "
                    "If null and mask_char is null, default '[REDACTED:{type}]' is used.",
    )
    mask_char: Optional[str] = Field(
        default=None,
        max_length=1,
        description="If set, replace each PII char with this char (overrides replacement).",
    )
    write_back: bool = Field(
        default=False,
        description="If true, persist redacted data back to the records.",
    )


class PIITextScanRequest(BaseModel):
    text: str = Field(..., max_length=200000)
    enabled_entities: Optional[List[str]] = Field(default=None)


class PIITextRedactRequest(PIITextScanRequest):
    replacement: Optional[str] = None
    mask_char: Optional[str] = Field(default=None, max_length=1)


# ─────────────────────────────────────────────────── helpers ──


async def _load_owned_dataset(
    db: AsyncSession, dataset_id: UUID, user_id: UUID
) -> Dataset:
    dataset = (
        await db.execute(
            select(Dataset).where(
                Dataset.id == dataset_id,
                Dataset.owner_id == user_id,
                Dataset.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบ Dataset ที่ระบุ",
        )
    return dataset


async def _load_records(
    db: AsyncSession,
    dataset_id: UUID,
    review_status: Optional[str],
    max_records: Optional[int],
) -> List[GeneratedRecord]:
    stmt = (
        select(GeneratedRecord)
        .where(
            GeneratedRecord.dataset_id == dataset_id,
            GeneratedRecord.deleted_at.is_(None),
        )
        .order_by(GeneratedRecord.created_at.asc())
    )
    if review_status:
        stmt = stmt.where(GeneratedRecord.review_status == review_status)
    if max_records:
        stmt = stmt.limit(max_records)
    return list((await db.execute(stmt)).scalars().all())


def _validate_entities(enabled: Optional[List[str]]) -> None:
    if not enabled:
        return
    valid = {e.value for e in PIIEntityType}
    bad = [e for e in enabled if e.upper() not in valid]
    if bad:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown entity type(s): {bad}. Valid: {sorted(valid)}",
        )


# ─────────────────────────────────────────────────── routes ──


@router.get("/pii/entity-types", response_model=ResponseBase[List[str]])
async def list_pii_entity_types(
    current_user: User = Depends(get_current_user),
) -> Any:
    """List all PII entity types the detector can recognize."""
    return ResponseBase(
        success=True,
        message="ดึงรายการประเภท PII สำเร็จ",
        data=[e.value for e in PIIEntityType],
    )


@router.post("/pii/scan-text", response_model=ResponseBase[dict])
async def scan_arbitrary_text(
    request: PIITextScanRequest,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Scan a single piece of text for PII (no DB lookup)."""
    _validate_entities(request.enabled_entities)
    detector = PIIDetectorService(enabled_entities=request.enabled_entities)
    findings = detector.scan_text(request.text)
    return ResponseBase(
        success=True,
        message="สแกน PII สำเร็จ",
        data={
            "total_findings": len(findings),
            "findings": [f.to_dict() for f in findings],
        },
    )


@router.post("/pii/redact-text", response_model=ResponseBase[dict])
async def redact_arbitrary_text(
    request: PIITextRedactRequest,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Redact PII in a single piece of text (no DB lookup)."""
    _validate_entities(request.enabled_entities)
    detector = PIIDetectorService(enabled_entities=request.enabled_entities)
    redacted, findings = detector.redact_text(
        request.text,
        replacement=request.replacement,
        mask_char=request.mask_char,
    )
    return ResponseBase(
        success=True,
        message="ลบ PII สำเร็จ",
        data={
            "redacted_text": redacted,
            "total_findings": len(findings),
            "findings": [f.to_dict() for f in findings],
        },
    )


@router.post("/datasets/{dataset_id}/pii-report", response_model=ResponseBase[dict])
async def scan_dataset_for_pii(
    dataset_id: UUID,
    request: PIIScanRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Run a PII scan over every record in a dataset and return a report."""
    _validate_entities(request.enabled_entities)
    await _load_owned_dataset(db, dataset_id, current_user.id)
    records = await _load_records(
        db, dataset_id, request.review_status, request.max_records
    )

    detector = PIIDetectorService(enabled_entities=request.enabled_entities)
    payloads = [
        {"id": str(r.id), **(r.data or {})} for r in records
    ]
    report = detector.scan_records(
        payloads,
        record_id_key="id",
        max_findings=request.max_findings,
    )

    return ResponseBase(
        success=True,
        message="สแกน PII ใน Dataset สำเร็จ",
        data=report.to_dict(),
    )


@router.post("/datasets/{dataset_id}/pii-redact", response_model=ResponseBase[dict])
async def redact_dataset_pii(
    dataset_id: UUID,
    request: PIIRedactRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Redact PII across all records in a dataset.

    By default this is a *dry run* — pass `write_back=true` to persist the
    redacted versions back to the database.
    """
    _validate_entities(request.enabled_entities)
    await _load_owned_dataset(db, dataset_id, current_user.id)
    records = await _load_records(
        db, dataset_id, request.review_status, request.max_records
    )

    detector = PIIDetectorService(enabled_entities=request.enabled_entities)
    total_findings = 0
    findings_by_type: dict = {}
    records_changed = 0
    sample: list = []

    for r in records:
        original = r.data or {}
        redacted, findings = detector.redact_record(
            original,
            replacement=request.replacement,
            mask_char=request.mask_char,
        )
        if findings:
            records_changed += 1
            total_findings += len(findings)
            for f in findings:
                findings_by_type[f.entity_type] = (
                    findings_by_type.get(f.entity_type, 0) + 1
                )
            if len(sample) < 10:
                sample.append({
                    "record_id": str(r.id),
                    "before": original,
                    "after": redacted,
                    "findings": [f.to_dict() for f in findings],
                })
            if request.write_back:
                r.data = redacted

    if request.write_back and records_changed:
        await db.commit()

    return ResponseBase(
        success=True,
        message=("ลบ PII และบันทึกสำเร็จ" if request.write_back
                 else "แสดงตัวอย่างการลบ PII (ยังไม่ได้บันทึก)"),
        data={
            "dataset_id": str(dataset_id),
            "total_records_scanned": len(records),
            "records_with_pii": records_changed,
            "total_findings": total_findings,
            "findings_by_type": findings_by_type,
            "write_back_applied": request.write_back,
            "sample_redactions": sample,
        },
    )
