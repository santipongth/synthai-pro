"""
Export Service - Data Export Utilities
======================================

This service provides utilities for exporting data in various formats
including JSON, CSV, and JSONL.

Features:
    - JSON export with pretty printing
    - CSV export with proper escaping
    - JSONL export for streaming
    - Batch export support
    - Thai language content support

Example:
    >>> service = ExportService()
    >>> json_data = await service.export_to_json(generations, pretty=True)
    >>> csv_data = await service.export_to_csv(evaluations)
"""

import json
import csv
import io
import logging
from typing import List, Dict, Any, Optional, Union, AsyncIterator
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..models.generation import GenerationRecord as Generation

# Stubs for missing models
class Evaluation:
    pass

class LLMResponse:
    pass

logger = logging.getLogger(__name__)


class ExportFormat(str, Enum):
    """Supported export formats."""
    JSON = "json"
    CSV = "csv"
    JSONL = "jsonl"
    XLSX = "xlsx"
    PARQUET = "parquet"
    # Extended formats for fine-tuning
    ALPACA = "alpaca"
    SHAREGPT = "sharegpt"
    DPO = "dpo"
    RLHF = "rlhf"
    HF_DATASET = "hf_dataset"
    OPENAI_FINETUNE = "openai_finetune"


@dataclass
class ExportResult:
    """Result of an export operation."""
    data: Union[str, bytes]
    format: ExportFormat
    record_count: int
    filename: str
    content_type: str


class ExportService:
    """
    Service for exporting data in various formats.
    
    This service provides methods to export database records
    and other data structures in JSON, CSV, and JSONL formats.
    
    Supported Data Types:
        - Generations: LLM generation results
        - Evaluations: Response evaluations
        - LLM Responses: Individual provider responses
        - Custom data: Any list of dictionaries
    
    Attributes:
        DEFAULT_ENCODING: Default text encoding (UTF-8)
        CSV_DELIMITER: CSV field delimiter
        MAX_RECORDS: Maximum records per export (safety limit)
    """
    
    DEFAULT_ENCODING = "utf-8"
    CSV_DELIMITER = ","
    MAX_RECORDS = 10000
    
    def __init__(self):
        """Initialize the Export Service."""
        logger.info("ExportService initialized")
    
    async def export_to_json(
        self,
        data: List[Dict[str, Any]],
        pretty: bool = True,
        include_metadata: bool = True
    ) -> ExportResult:
        """
        Export data to JSON format.
        
        Args:
            data: List of dictionaries to export
            pretty: Whether to pretty-print JSON
            include_metadata: Whether to include export metadata
            
        Returns:
            ExportResult with JSON data
            
        Raises:
            ValueError: If data exceeds maximum records
            
        Example:
            >>> data = [{"id": 1, "text": "Hello"}]
            >>> result = await service.export_to_json(data)
            >>> print(result.data)
        """
        if len(data) > self.MAX_RECORDS:
            raise ValueError(
                f"Data exceeds maximum of {self.MAX_RECORDS} records"
            )
        
        export_data = {
            "records": data,
            "exported_at": datetime.utcnow().isoformat(),
            "record_count": len(data)
        } if include_metadata else data
        
        indent = 2 if pretty else None
        json_str = json.dumps(
            export_data,
            ensure_ascii=False,
            indent=indent,
            default=self._json_serializer
        )
        
        filename = f"export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        
        logger.info("Exported %d records to JSON", len(data))
        
        return ExportResult(
            data=json_str,
            format=ExportFormat.JSON,
            record_count=len(data),
            filename=filename,
            content_type="application/json"
        )
    
    async def export_to_csv(
        self,
        data: List[Dict[str, Any]],
        columns: Optional[List[str]] = None,
        include_header: bool = True
    ) -> ExportResult:
        """
        Export data to CSV format.
        
        Args:
            data: List of dictionaries to export
            columns: Specific columns to include (auto-detect if None)
            include_header: Whether to include header row
            
        Returns:
            ExportResult with CSV data
            
        Raises:
            ValueError: If data is empty or exceeds maximum
            
        Example:
            >>> data = [{"name": "Test", "score": 0.9}]
            >>> result = await service.export_to_csv(data)
            >>> print(result.data)
        """
        if not data:
            raise ValueError("Cannot export empty data to CSV")
        
        if len(data) > self.MAX_RECORDS:
            raise ValueError(
                f"Data exceeds maximum of {self.MAX_RECORDS} records"
            )
        
        # Auto-detect columns if not specified
        if columns is None:
            columns = list(data[0].keys())
        
        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(
            output,
            delimiter=self.CSV_DELIMITER,
            quoting=csv.QUOTE_MINIMAL,
            lineterminator='\n'
        )
        
        # Write header
        if include_header:
            writer.writerow(columns)
        
        # Write data rows
        for record in data:
            row = []
            for col in columns:
                value = record.get(col, "")
                # Convert complex types to string
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, ensure_ascii=False)
                elif isinstance(value, datetime):
                    value = value.isoformat()
                row.append(value)
            writer.writerow(row)
        
        csv_data = output.getvalue()
        output.close()
        
        filename = f"export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        
        logger.info("Exported %d records to CSV", len(data))
        
        return ExportResult(
            data=csv_data,
            format=ExportFormat.CSV,
            record_count=len(data),
            filename=filename,
            content_type="text/csv"
        )
    
    async def export_to_jsonl(
        self,
        data: List[Dict[str, Any]]
    ) -> ExportResult:
        """
        Export data to JSONL (JSON Lines) format.
        
        Each record is on a separate line as a JSON object.
        This format is ideal for streaming and large datasets.
        
        Args:
            data: List of dictionaries to export
            
        Returns:
            ExportResult with JSONL data
            
        Raises:
            ValueError: If data exceeds maximum records
            
        Example:
            >>> data = [{"id": 1}, {"id": 2}]
            >>> result = await service.export_to_jsonl(data)
            >>> print(result.data)
            {"id": 1}
            {"id": 2}
        """
        if len(data) > self.MAX_RECORDS:
            raise ValueError(
                f"Data exceeds maximum of {self.MAX_RECORDS} records"
            )
        
        lines = []
        for record in data:
            line = json.dumps(
                record,
                ensure_ascii=False,
                default=self._json_serializer
            )
            lines.append(line)
        
        jsonl_data = '\n'.join(lines)
        
        filename = f"export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"
        
        logger.info("Exported %d records to JSONL", len(data))
        
        return ExportResult(
            data=jsonl_data,
            format=ExportFormat.JSONL,
            record_count=len(data),
            filename=filename,
            content_type="application/jsonlines"
        )
    
    async def export_generations(
        self,
        db: AsyncSession,
        user_id: Optional[str] = None,
        since: Optional[datetime] = None,
        format: ExportFormat = ExportFormat.JSON,
        include_responses: bool = True
    ) -> ExportResult:
        """
        Export generation records from database.
        
        Args:
            db: Database session
            user_id: Optional user filter
            since: Optional date filter
            format: Export format
            include_responses: Whether to include LLM responses
            
        Returns:
            ExportResult with exported data
            
        Example:
            >>> result = await service.export_generations(
            ...     db,
            ...     user_id="user_123",
            ...     format=ExportFormat.CSV
            ... )
        """
        # Build query
        query = select(Generation)
        
        if user_id:
            query = query.where(Generation.user_id == user_id)
        
        if since:
            query = query.where(Generation.created_at >= since)
        
        query = query.order_by(Generation.created_at.desc()).limit(self.MAX_RECORDS)
        
        result = await db.execute(query)
        generations = result.scalars().all()
        
        # Convert to dictionaries
        data = []
        for gen in generations:
            gen_dict = {
                "id": gen.id,
                "user_id": gen.user_id,
                "prompt": gen.prompt,
                "selected_response": gen.selected_response,
                "selected_provider": gen.selected_provider,
                "consensus_level": gen.consensus_level,
                "consensus_score": gen.consensus_score,
                "rag_enabled": gen.rag_enabled,
                "created_at": gen.created_at.isoformat()
            }
            
            if include_responses:
                gen_dict["responses"] = [
                    {
                        "provider": resp.provider,
                        "response": resp.response,
                        "latency_ms": resp.latency_ms,
                        "success": resp.success
                    }
                    for resp in gen.responses
                ]
            
            data.append(gen_dict)
        
        # Export based on format
        if format == ExportFormat.JSON:
            return await self.export_to_json(data)
        elif format == ExportFormat.CSV:
            return await self.export_to_csv(data)
        elif format == ExportFormat.JSONL:
            return await self.export_to_jsonl(data)
        
        raise ValueError(f"Unsupported format: {format}")
    
    async def export_evaluations(
        self,
        db: AsyncSession,
        user_id: Optional[str] = None,
        since: Optional[datetime] = None,
        format: ExportFormat = ExportFormat.JSON
    ) -> ExportResult:
        """
        Export evaluation records from database.
        
        Args:
            db: Database session
            user_id: Optional user filter
            since: Optional date filter
            format: Export format
            
        Returns:
            ExportResult with exported data
        """
        query = select(Evaluation)
        
        if user_id:
            # Join with Generation to filter by user
            query = query.join(Generation).where(Generation.user_id == user_id)
        
        if since:
            query = query.where(Evaluation.created_at >= since)
        
        query = query.order_by(Evaluation.created_at.desc()).limit(self.MAX_RECORDS)
        
        result = await db.execute(query)
        evaluations = result.scalars().all()
        
        # Convert to dictionaries
        data = []
        for eval in evaluations:
            data.append({
                "id": eval.id,
                "generation_id": eval.generation_id,
                "prompt": eval.prompt,
                "response": eval.response,
                "provider": eval.provider,
                "overall_score": eval.overall_score,
                "weighted_score": eval.weighted_score,
                "level": eval.level,
                "dimensions": eval.dimensions,
                "decision": eval.decision,
                "feedback_th": eval.feedback_th,
                "created_at": eval.created_at.isoformat()
            })
        
        if format == ExportFormat.JSON:
            return await self.export_to_json(data)
        elif format == ExportFormat.CSV:
            return await self.export_to_csv(data)
        elif format == ExportFormat.JSONL:
            return await self.export_to_jsonl(data)
        
        raise ValueError(f"Unsupported format: {format}")
    
    async def stream_jsonl(
        self,
        data_iterator: AsyncIterator[Dict[str, Any]]
    ) -> AsyncIterator[str]:
        """
        Stream data as JSONL format.
        
        Args:
            data_iterator: Async iterator of dictionaries
            
        Yields:
            JSON lines
            
        Example:
            >>> async for line in service.stream_jsonl(data_iterator):
            ...     print(line)
        """
        async for record in data_iterator:
            line = json.dumps(
                record,
                ensure_ascii=False,
                default=self._json_serializer
            )
            yield line + '\n'
    
    def _json_serializer(self, obj: Any) -> Any:
        """Custom JSON serializer for non-standard types."""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, set):
            return list(obj)
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
    
    async def validate_export_data(
        self,
        data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Validate data before export.
        
        Args:
            data: Data to validate
            
        Returns:
            Validation result with status and issues
        """
        issues = []
        
        if not data:
            issues.append("Data is empty")
        
        if len(data) > self.MAX_RECORDS:
            issues.append(f"Data exceeds maximum of {self.MAX_RECORDS} records")
        
        # Check for consistent keys
        if data:
            first_keys = set(data[0].keys())
            for i, record in enumerate(data[1:], 2):
                record_keys = set(record.keys())
                if record_keys != first_keys:
                    issues.append(
                        f"Record {i} has different keys than first record"
                    )
        
        return {
            "valid": len(issues) == 0,
            "record_count": len(data),
            "issues": issues
        }
    
    async def export_to_alpaca(
        self,
        data: List[Dict[str, Any]]
    ) -> ExportResult:
        """
        Export data in Alpaca format for instruction fine-tuning.

        Alpaca format: [{"instruction": ..., "input": ..., "output": ...}]
        Maps from generated_records data fields.
        """
        alpaca_records = []
        for record in data:
            record_data = record.get("data", record)

            # Try to map common field names to Alpaca format
            instruction = (
                record_data.get("instruction") or
                record_data.get("question") or
                record_data.get("prompt") or
                record_data.get("input") or
                str(record_data)[:200]
            )
            output = (
                record_data.get("output") or
                record_data.get("answer") or
                record_data.get("response") or
                record_data.get("completion") or
                ""
            )
            context = record_data.get("context") or record_data.get("input") or ""

            alpaca_records.append({
                "instruction": instruction,
                "input": context if context != instruction else "",
                "output": output,
            })

        jsonl_lines = [
            json.dumps(r, ensure_ascii=False) for r in alpaca_records
        ]
        content = "\n".join(jsonl_lines)

        filename = f"alpaca_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"
        return ExportResult(
            data=content,
            format=ExportFormat.JSONL,
            record_count=len(alpaca_records),
            filename=filename,
            content_type="application/jsonlines"
        )

    async def export_to_sharegpt(
        self,
        data: List[Dict[str, Any]]
    ) -> ExportResult:
        """
        Export data in ShareGPT format for chat fine-tuning.

        ShareGPT format: [{"conversations": [{"from": "human", "value": ...}, {"from": "gpt", "value": ...}]}]
        """
        sharegpt_records = []
        for record in data:
            record_data = record.get("data", record)

            human_msg = (
                record_data.get("question") or
                record_data.get("instruction") or
                record_data.get("prompt") or
                record_data.get("human") or
                record_data.get("user") or
                str(record_data)[:200]
            )
            gpt_msg = (
                record_data.get("answer") or
                record_data.get("output") or
                record_data.get("response") or
                record_data.get("assistant") or
                record_data.get("gpt") or
                ""
            )

            sharegpt_records.append({
                "conversations": [
                    {"from": "human", "value": human_msg},
                    {"from": "gpt", "value": gpt_msg},
                ]
            })

        jsonl_lines = [
            json.dumps(r, ensure_ascii=False) for r in sharegpt_records
        ]
        content = "\n".join(jsonl_lines)

        filename = f"sharegpt_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"
        return ExportResult(
            data=content,
            format=ExportFormat.JSONL,
            record_count=len(sharegpt_records),
            filename=filename,
            content_type="application/jsonlines"
        )

    async def export_to_dpo(
        self,
        data: List[Dict[str, Any]]
    ) -> ExportResult:
        """
        Export data in DPO (Direct Preference Optimization) format.

        DPO format: [{"prompt": ..., "chosen": ..., "rejected": ...}]
        Pairs approved records with low-quality alternatives.
        """
        dpo_records = []

        # Group by similar prompts to create pairs
        approved = [r for r in data if r.get("review_status") == "approved"]
        rejected = [r for r in data if r.get("review_status") in ["rejected", "flagged"]]

        # Create pairs
        for i, approved_rec in enumerate(approved):
            approved_data = approved_rec.get("data", approved_rec)
            prompt = (
                approved_data.get("question") or
                approved_data.get("instruction") or
                approved_data.get("prompt") or
                str(approved_data)[:200]
            )
            chosen = (
                approved_data.get("answer") or
                approved_data.get("output") or
                approved_data.get("response") or
                str(approved_data)
            )

            # Find a rejected pair or use a lower quality record
            if rejected and i < len(rejected):
                rejected_data = rejected[i].get("data", rejected[i])
                rejected_response = (
                    rejected_data.get("answer") or
                    rejected_data.get("output") or
                    rejected_data.get("response") or
                    str(rejected_data)
                )
            else:
                rejected_response = f"[Low quality version of: {chosen[:100]}...]"

            dpo_records.append({
                "prompt": prompt,
                "chosen": chosen,
                "rejected": rejected_response,
            })

        jsonl_lines = [
            json.dumps(r, ensure_ascii=False) for r in dpo_records
        ]
        content = "\n".join(jsonl_lines)

        filename = f"dpo_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"
        return ExportResult(
            data=content,
            format=ExportFormat.JSONL,
            record_count=len(dpo_records),
            filename=filename,
            content_type="application/jsonlines"
        )

    async def export_to_rlhf(
        self,
        data: List[Dict[str, Any]],
    ) -> ExportResult:
        """
        Export data in RLHF preference format.

        RLHF format: [{"prompt": ..., "responses": [{"text": ..., "reward": ...}, ...]}]
        Reward signals are derived from quality_score / confidence_score on each record.
        Multiple responses per prompt allow training reward models.
        """
        # Group records by prompt so we can emit multiple responses per prompt
        from collections import defaultdict
        groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        for record in data:
            record_data = record.get("data", record)
            prompt = (
                record_data.get("question")
                or record_data.get("instruction")
                or record_data.get("prompt")
                or str(record_data)[:200]
            )
            response = (
                record_data.get("answer")
                or record_data.get("output")
                or record_data.get("response")
                or str(record_data)
            )
            reward = (
                record.get("quality_score")
                if record.get("quality_score") is not None
                else record.get("confidence_score")
            )
            groups[prompt].append(
                {
                    "text": response,
                    "reward": float(reward) if reward is not None else 0.0,
                    "metadata": {
                        "review_status": record.get("review_status"),
                        "record_id": str(record.get("id", "")),
                    },
                }
            )

        rlhf_records = [
            {
                "prompt": prompt,
                "responses": sorted(responses, key=lambda r: r["reward"], reverse=True),
            }
            for prompt, responses in groups.items()
        ]

        lines = [json.dumps(r, ensure_ascii=False, default=self._json_serializer) for r in rlhf_records]
        content = "\n".join(lines)

        filename = f"rlhf_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"
        return ExportResult(
            data=content,
            format=ExportFormat.RLHF,
            record_count=len(rlhf_records),
            filename=filename,
            content_type="application/jsonlines",
        )

    async def export_to_openai_finetune(
        self,
        data: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
    ) -> ExportResult:
        """
        Export data in OpenAI fine-tuning chat format.

        Format: {"messages": [{"role": "system"|"user"|"assistant", "content": ...}]}
        """
        records: List[Dict[str, Any]] = []
        for record in data:
            record_data = record.get("data", record)
            user_msg = (
                record_data.get("question")
                or record_data.get("instruction")
                or record_data.get("prompt")
                or record_data.get("user")
                or str(record_data)[:200]
            )
            assistant_msg = (
                record_data.get("answer")
                or record_data.get("output")
                or record_data.get("response")
                or record_data.get("assistant")
                or ""
            )
            messages: List[Dict[str, str]] = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": str(user_msg)})
            messages.append({"role": "assistant", "content": str(assistant_msg)})
            records.append({"messages": messages})

        lines = [json.dumps(r, ensure_ascii=False, default=self._json_serializer) for r in records]
        content = "\n".join(lines)
        filename = f"openai_finetune_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"
        return ExportResult(
            data=content,
            format=ExportFormat.OPENAI_FINETUNE,
            record_count=len(records),
            filename=filename,
            content_type="application/jsonlines",
        )

    async def export_to_parquet(
        self,
        data: List[Dict[str, Any]],
    ) -> ExportResult:
        """
        Export data as a Parquet file (Hugging Face datasets-compatible).

        Flattens records by extracting `data` if present and stringifying nested values.
        """
        import io as _io
        import pandas as pd

        if not data:
            raise ValueError("Cannot export empty data to Parquet")
        if len(data) > self.MAX_RECORDS:
            raise ValueError(f"Data exceeds maximum of {self.MAX_RECORDS} records")

        normalized: List[Dict[str, Any]] = []
        for record in data:
            payload = record.get("data") if isinstance(record.get("data"), dict) else record
            row: Dict[str, Any] = {}
            for k, v in payload.items():
                if isinstance(v, (dict, list)):
                    row[k] = json.dumps(v, ensure_ascii=False, default=self._json_serializer)
                elif isinstance(v, datetime):
                    row[k] = v.isoformat()
                else:
                    row[k] = v
            normalized.append(row)

        df = pd.DataFrame(normalized)
        buf = _io.BytesIO()
        df.to_parquet(buf, engine="pyarrow", compression="snappy", index=False)
        content = buf.getvalue()

        filename = f"export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.parquet"
        logger.info("Exported %d records to Parquet (%d bytes)", len(normalized), len(content))
        return ExportResult(
            data=content,
            format=ExportFormat.PARQUET,
            record_count=len(normalized),
            filename=filename,
            content_type="application/octet-stream",
        )

    async def export_to_hf_dataset(
        self,
        data: List[Dict[str, Any]],
        splits: Optional[Dict[str, float]] = None,
    ) -> ExportResult:
        """
        Export data as a Hugging Face datasets-compatible Parquet bundle.

        Single split when `splits` is None; otherwise expects e.g.
        {"train": 0.8, "validation": 0.1, "test": 0.1} and returns a zip of
        per-split parquet files. The returned content is a zip archive with a
        top-level `dataset_info.json` so `datasets.load_dataset("parquet", data_files=...)`
        works directly.
        """
        import io as _io
        import zipfile
        import pandas as pd

        if not data:
            raise ValueError("Cannot export empty data to HF dataset")

        # Build dataframe (re-uses parquet normalization)
        normalized: List[Dict[str, Any]] = []
        for record in data:
            payload = record.get("data") if isinstance(record.get("data"), dict) else record
            row: Dict[str, Any] = {}
            for k, v in payload.items():
                if isinstance(v, (dict, list)):
                    row[k] = json.dumps(v, ensure_ascii=False, default=self._json_serializer)
                elif isinstance(v, datetime):
                    row[k] = v.isoformat()
                else:
                    row[k] = v
            normalized.append(row)

        df = pd.DataFrame(normalized)

        if not splits:
            splits = {"train": 1.0}
        ratios = list(splits.items())
        total_ratio = sum(r for _, r in ratios)
        if abs(total_ratio - 1.0) > 0.01:
            raise ValueError(f"Split ratios must sum to 1.0 (got {total_ratio})")

        # Deterministic shuffle, then slice
        df_shuffled = df.sample(frac=1.0, random_state=42).reset_index(drop=True)

        archive = _io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
            start = 0
            split_files: Dict[str, str] = {}
            for name, ratio in ratios:
                count = int(round(len(df_shuffled) * ratio))
                slice_df = df_shuffled.iloc[start : start + count]
                start += count

                pq_buf = _io.BytesIO()
                slice_df.to_parquet(pq_buf, engine="pyarrow", compression="snappy", index=False)
                arcname = f"{name}.parquet"
                zf.writestr(arcname, pq_buf.getvalue())
                split_files[name] = arcname

            info = {
                "format": "parquet",
                "exported_at": datetime.utcnow().isoformat(),
                "total_records": len(df_shuffled),
                "splits": {
                    name: {"file": split_files[name]}
                    for name in split_files
                },
                "columns": list(df.columns),
            }
            zf.writestr("dataset_info.json", json.dumps(info, ensure_ascii=False, indent=2))

        content = archive.getvalue()
        filename = f"hf_dataset_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.zip"
        return ExportResult(
            data=content,
            format=ExportFormat.HF_DATASET,
            record_count=len(df_shuffled),
            filename=filename,
            content_type="application/zip",
        )

    async def push_to_hf_hub(
        self,
        data: List[Dict[str, Any]],
        repo_id: str,
        token: str,
        private: bool = True,
        splits: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """
        Push a dataset directly to the Hugging Face Hub.

        Creates the repo (if missing), uploads each split as a parquet file,
        and uploads a README.md. Returns the repo URL + file list.
        """
        import os
        import tempfile
        import pandas as pd
        from huggingface_hub import HfApi

        if not data:
            raise ValueError("Cannot push empty dataset")
        if not repo_id or "/" not in repo_id:
            raise ValueError("repo_id must be 'username/dataset-name'")

        api = HfApi(token=token)
        # idempotent create
        api.create_repo(repo_id=repo_id, repo_type="dataset", private=private, exist_ok=True)

        normalized: List[Dict[str, Any]] = []
        for record in data:
            payload = record.get("data") if isinstance(record.get("data"), dict) else record
            row: Dict[str, Any] = {}
            for k, v in payload.items():
                if isinstance(v, (dict, list)):
                    row[k] = json.dumps(v, ensure_ascii=False, default=self._json_serializer)
                elif isinstance(v, datetime):
                    row[k] = v.isoformat()
                else:
                    row[k] = v
            normalized.append(row)

        df = pd.DataFrame(normalized)
        if not splits:
            splits = {"train": 1.0}
        ratios = list(splits.items())
        total_ratio = sum(r for _, r in ratios)
        if abs(total_ratio - 1.0) > 0.01:
            raise ValueError(f"Split ratios must sum to 1.0 (got {total_ratio})")
        df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)

        uploaded: List[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            start = 0
            for name, ratio in ratios:
                count = int(round(len(df) * ratio))
                slice_df = df.iloc[start : start + count]
                start += count
                local = os.path.join(tmp, f"{name}.parquet")
                slice_df.to_parquet(local, engine="pyarrow", compression="snappy", index=False)
                api.upload_file(
                    path_or_fileobj=local,
                    path_in_repo=f"data/{name}.parquet",
                    repo_id=repo_id,
                    repo_type="dataset",
                )
                uploaded.append(f"data/{name}.parquet")

            readme = (
                f"# {repo_id.split('/')[-1]}\n\n"
                f"Generated by SynthAI Pro on {datetime.utcnow().isoformat()}.\n\n"
                f"## Splits\n\n"
                + "\n".join(f"- `{name}`: {int(round(len(df) * r))} records" for name, r in ratios)
            )
            readme_path = os.path.join(tmp, "README.md")
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(readme)
            api.upload_file(
                path_or_fileobj=readme_path,
                path_in_repo="README.md",
                repo_id=repo_id,
                repo_type="dataset",
            )
            uploaded.append("README.md")

        return {
            "repo_id": repo_id,
            "repo_url": f"https://huggingface.co/datasets/{repo_id}",
            "private": private,
            "uploaded_files": uploaded,
            "record_count": len(df),
        }

    async def format_records(
        self,
        data: List[Dict[str, Any]],
        export_format: ExportFormat,
        **kwargs: Any,
    ) -> ExportResult:
        """Dispatcher: format `data` into the requested ExportFormat."""
        fmt = export_format if isinstance(export_format, ExportFormat) else ExportFormat(export_format)
        if fmt == ExportFormat.JSON:
            return await self.export_to_json(data, pretty=kwargs.get("pretty", True))
        if fmt == ExportFormat.JSONL:
            return await self.export_to_jsonl(data)
        if fmt == ExportFormat.CSV:
            return await self.export_to_csv(data)
        if fmt == ExportFormat.PARQUET:
            return await self.export_to_parquet(data)
        if fmt == ExportFormat.ALPACA:
            return await self.export_to_alpaca(data)
        if fmt == ExportFormat.SHAREGPT:
            return await self.export_to_sharegpt(data)
        if fmt == ExportFormat.DPO:
            return await self.export_to_dpo(data)
        if fmt == ExportFormat.RLHF:
            return await self.export_to_rlhf(data)
        if fmt == ExportFormat.OPENAI_FINETUNE:
            return await self.export_to_openai_finetune(data, system_prompt=kwargs.get("system_prompt"))
        if fmt == ExportFormat.HF_DATASET:
            return await self.export_to_hf_dataset(data, splits=kwargs.get("splits"))
        raise ValueError(f"Unsupported export format: {fmt}")

    def get_supported_formats(self) -> List[Dict[str, str]]:
        """Get list of supported export formats."""
        return [
            {
                "format": ExportFormat.JSON.value,
                "description": "JavaScript Object Notation - Human readable",
                "content_type": "application/json",
                "extension": ".json"
            },
            {
                "format": ExportFormat.CSV.value,
                "description": "Comma Separated Values - Spreadsheet compatible",
                "content_type": "text/csv",
                "extension": ".csv"
            },
            {
                "format": ExportFormat.JSONL.value,
                "description": "JSON Lines - Streaming format",
                "content_type": "application/jsonlines",
                "extension": ".jsonl"
            },
            {
                "format": ExportFormat.ALPACA.value,
                "description": "Alpaca format for instruction fine-tuning",
                "content_type": "application/jsonlines",
                "extension": ".jsonl"
            },
            {
                "format": ExportFormat.SHAREGPT.value,
                "description": "ShareGPT format for chat fine-tuning",
                "content_type": "application/jsonlines",
                "extension": ".jsonl"
            },
            {
                "format": ExportFormat.DPO.value,
                "description": "DPO format for Direct Preference Optimization",
                "content_type": "application/jsonlines",
                "extension": ".jsonl"
            },
            {
                "format": ExportFormat.RLHF.value,
                "description": "RLHF preference format with reward signals",
                "content_type": "application/jsonlines",
                "extension": ".jsonl",
            },
            {
                "format": ExportFormat.OPENAI_FINETUNE.value,
                "description": "OpenAI chat fine-tuning format",
                "content_type": "application/jsonlines",
                "extension": ".jsonl",
            },
            {
                "format": ExportFormat.PARQUET.value,
                "description": "Apache Parquet (Hugging Face datasets-compatible)",
                "content_type": "application/octet-stream",
                "extension": ".parquet",
            },
            {
                "format": ExportFormat.HF_DATASET.value,
                "description": "Hugging Face datasets bundle (Parquet + dataset_info.json zip)",
                "content_type": "application/zip",
                "extension": ".zip",
            },
        ]
