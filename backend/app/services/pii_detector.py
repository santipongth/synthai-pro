"""
PII Detection & Redaction Service.

Self-contained regex + checksum recognizers for personally identifiable
information. No spaCy model required — works offline with zero downloads.

Detected entity types:
    EMAIL          — RFC-ish email regex
    PHONE          — international + Thai phone formats
    CREDIT_CARD    — 13–19 digit numbers passing Luhn check
    US_SSN         — XXX-XX-XXXX
    THAI_NATIONAL_ID — 13 digits passing weighted checksum
    IP_ADDRESS     — IPv4
    URL            — http(s) URLs (often correlate with PII context)
    IBAN           — basic IBAN pattern
    PASSPORT       — common passport patterns
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, Tuple


class PIIEntityType(str, Enum):
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    CREDIT_CARD = "CREDIT_CARD"
    US_SSN = "US_SSN"
    THAI_NATIONAL_ID = "THAI_NATIONAL_ID"
    IP_ADDRESS = "IP_ADDRESS"
    URL = "URL"
    IBAN = "IBAN"
    PASSPORT = "PASSPORT"


@dataclass
class PIIFinding:
    entity_type: str
    text: str
    start: int
    end: int
    score: float
    field: Optional[str] = None  # which dict key the finding was in (when scanning records)
    record_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PIIScanReport:
    total_records: int
    records_with_pii: int
    total_findings: int
    findings_by_type: Dict[str, int] = field(default_factory=dict)
    findings: List[PIIFinding] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_records": self.total_records,
            "records_with_pii": self.records_with_pii,
            "total_findings": self.total_findings,
            "findings_by_type": self.findings_by_type,
            "findings": [f.to_dict() for f in self.findings],
        }


# ─────────────────────────────────────────────────── regex catalogue ──

# Email — close to RFC 5322 simple form
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

# International + Thai phone formats. Examples matched:
#   +66 81 234 5678, 081-234-5678, (02) 123-4567, +1-555-123-4567
_PHONE_RE = re.compile(
    r"(?:(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{1,4}\)?[\s\-.]?)?\d{2,4}[\s\-.]?\d{2,4}[\s\-.]?\d{2,4})"
)

_CREDIT_CARD_RE = re.compile(r"\b(?:\d[ \-]?){12,18}\d\b")

_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

_THAI_NATIONAL_ID_RE = re.compile(r"\b\d{13}\b|\b\d-\d{4}-\d{5}-\d{2}-\d\b")

_IPV4_RE = re.compile(
    r"\b(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?:\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}\b"
)

_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")

_PASSPORT_RE = re.compile(r"\b[A-Z]{1,2}\d{6,9}\b")


def _luhn_check(digits: str) -> bool:
    """Validate a numeric string via the Luhn algorithm."""
    if not digits or not digits.isdigit():
        return False
    total = 0
    parity = len(digits) % 2
    for i, d in enumerate(digits):
        n = int(d)
        if i % 2 == parity:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _thai_id_check(digits: str) -> bool:
    """Validate a 13-digit Thai national ID via the official weighted checksum."""
    if len(digits) != 13 or not digits.isdigit():
        return False
    weights = [13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
    total = sum(int(d) * w for d, w in zip(digits[:12], weights))
    check = (11 - (total % 11)) % 10
    return check == int(digits[12])


# ─────────────────────────────────────────────────── service ──


class PIIDetectorService:
    """Detect, report, and redact PII in text + structured records."""

    DEFAULT_REPLACEMENT = "[REDACTED:{type}]"

    def __init__(self, enabled_entities: Optional[Iterable[str]] = None):
        if enabled_entities:
            self.enabled = {e.upper() for e in enabled_entities}
        else:
            self.enabled = {e.value for e in PIIEntityType}

    # ─────────────────────────────── core text scanning ──

    def scan_text(self, text: str) -> List[PIIFinding]:
        if not text or not isinstance(text, str):
            return []

        findings: List[PIIFinding] = []

        if PIIEntityType.EMAIL.value in self.enabled:
            for m in _EMAIL_RE.finditer(text):
                findings.append(self._mk(PIIEntityType.EMAIL, m, score=0.95))

        if PIIEntityType.URL.value in self.enabled:
            for m in _URL_RE.finditer(text):
                findings.append(self._mk(PIIEntityType.URL, m, score=0.85))

        if PIIEntityType.CREDIT_CARD.value in self.enabled:
            for m in _CREDIT_CARD_RE.finditer(text):
                digits = re.sub(r"[ \-]", "", m.group())
                if 13 <= len(digits) <= 19 and _luhn_check(digits):
                    findings.append(self._mk(PIIEntityType.CREDIT_CARD, m, score=0.95))

        if PIIEntityType.US_SSN.value in self.enabled:
            for m in _SSN_RE.finditer(text):
                findings.append(self._mk(PIIEntityType.US_SSN, m, score=0.9))

        if PIIEntityType.THAI_NATIONAL_ID.value in self.enabled:
            for m in _THAI_NATIONAL_ID_RE.finditer(text):
                digits = re.sub(r"[\s\-]", "", m.group())
                if _thai_id_check(digits):
                    findings.append(self._mk(PIIEntityType.THAI_NATIONAL_ID, m, score=0.99))
                else:
                    findings.append(self._mk(PIIEntityType.THAI_NATIONAL_ID, m, score=0.5))

        if PIIEntityType.IP_ADDRESS.value in self.enabled:
            for m in _IPV4_RE.finditer(text):
                findings.append(self._mk(PIIEntityType.IP_ADDRESS, m, score=0.85))

        if PIIEntityType.IBAN.value in self.enabled:
            for m in _IBAN_RE.finditer(text):
                findings.append(self._mk(PIIEntityType.IBAN, m, score=0.85))

        if PIIEntityType.PASSPORT.value in self.enabled:
            for m in _PASSPORT_RE.finditer(text):
                findings.append(self._mk(PIIEntityType.PASSPORT, m, score=0.6))

        # Phone needs context — run last and skip overlaps with stronger findings
        if PIIEntityType.PHONE.value in self.enabled:
            occupied = {(f.start, f.end) for f in findings}
            for m in _PHONE_RE.finditer(text):
                digits = re.sub(r"\D", "", m.group())
                if len(digits) < 7 or len(digits) > 15:
                    continue
                if any(s <= m.start() < e or s < m.end() <= e for s, e in occupied):
                    continue
                findings.append(self._mk(PIIEntityType.PHONE, m, score=0.7))

        return findings

    def redact_text(
        self,
        text: str,
        replacement: Optional[str] = None,
        mask_char: Optional[str] = None,
    ) -> Tuple[str, List[PIIFinding]]:
        """Return (redacted_text, findings). replacement template uses {type} placeholder."""
        findings = self.scan_text(text)
        if not findings:
            return text, []

        # Apply replacements right-to-left so offsets stay valid
        sorted_f = sorted(findings, key=lambda f: f.start, reverse=True)
        out = text
        repl_template = replacement if replacement is not None else self.DEFAULT_REPLACEMENT
        for f in sorted_f:
            if mask_char:
                masked = mask_char * (f.end - f.start)
                out = out[: f.start] + masked + out[f.end :]
            else:
                out = out[: f.start] + repl_template.format(type=f.entity_type) + out[f.end :]
        return out, findings

    # ─────────────────────────────── record scanning ──

    def scan_record(
        self,
        record: Dict[str, Any],
        record_id: Optional[str] = None,
    ) -> List[PIIFinding]:
        """Recursively scan all string-valued fields in a dict."""
        out: List[PIIFinding] = []
        for path, value in self._iter_string_fields(record):
            for f in self.scan_text(value):
                f.field = path
                f.record_id = record_id
                out.append(f)
        return out

    def scan_records(
        self,
        records: List[Dict[str, Any]],
        record_id_key: str = "id",
        max_findings: Optional[int] = None,
    ) -> PIIScanReport:
        report = PIIScanReport(
            total_records=len(records),
            records_with_pii=0,
            total_findings=0,
        )
        for record in records:
            rid = str(record.get(record_id_key, "")) if record_id_key in record else None
            findings = self.scan_record(record, record_id=rid)
            if findings:
                report.records_with_pii += 1
                for f in findings:
                    report.findings_by_type[f.entity_type] = (
                        report.findings_by_type.get(f.entity_type, 0) + 1
                    )
                    report.total_findings += 1
                    if max_findings is None or len(report.findings) < max_findings:
                        report.findings.append(f)
        return report

    def redact_record(
        self,
        record: Dict[str, Any],
        replacement: Optional[str] = None,
        mask_char: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], List[PIIFinding]]:
        """Return (redacted_copy, findings). Recurses into nested dicts/lists."""
        all_findings: List[PIIFinding] = []
        redacted = self._deep_redact(record, replacement, mask_char, all_findings, path="")
        return redacted, all_findings

    # ─────────────────────────────── helpers ──

    def _mk(self, etype: PIIEntityType, match: re.Match, score: float) -> PIIFinding:
        return PIIFinding(
            entity_type=etype.value,
            text=match.group(),
            start=match.start(),
            end=match.end(),
            score=score,
        )

    def _iter_string_fields(self, obj: Any, path: str = ""):
        if isinstance(obj, str):
            yield path, obj
        elif isinstance(obj, dict):
            for k, v in obj.items():
                child = f"{path}.{k}" if path else str(k)
                yield from self._iter_string_fields(v, child)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                child = f"{path}[{i}]"
                yield from self._iter_string_fields(v, child)
        # other primitives (numbers, bools, None) skipped

    def _deep_redact(
        self,
        obj: Any,
        replacement: Optional[str],
        mask_char: Optional[str],
        accumulator: List[PIIFinding],
        path: str,
    ) -> Any:
        if isinstance(obj, str):
            redacted, findings = self.redact_text(obj, replacement, mask_char)
            for f in findings:
                f.field = path
                accumulator.append(f)
            return redacted
        if isinstance(obj, dict):
            return {
                k: self._deep_redact(
                    v,
                    replacement,
                    mask_char,
                    accumulator,
                    f"{path}.{k}" if path else str(k),
                )
                for k, v in obj.items()
            }
        if isinstance(obj, list):
            return [
                self._deep_redact(
                    v,
                    replacement,
                    mask_char,
                    accumulator,
                    f"{path}[{i}]",
                )
                for i, v in enumerate(obj)
            ]
        return obj


__all__ = [
    "PIIDetectorService",
    "PIIEntityType",
    "PIIFinding",
    "PIIScanReport",
]
