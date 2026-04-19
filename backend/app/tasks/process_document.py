"""
SynthAI Pro - Document Processing Tasks

Celery tasks for document processing including text extraction,
analysis, and transformation with retry logic and progress tracking.
"""

import os
import io
import asyncio
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError, SoftTimeLimitExceeded

from app.tasks.celery_app import celery_app, QUEUE_DOCUMENTS
from app.models.document import DocumentStatus, DocumentType

# Configure logging
logger = logging.getLogger(__name__)

# Maximum file sizes (in MB)
MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


# ==================== Helper Functions ====================

def get_db_session():
    """Get database session for task execution."""
    from app.db.session import SessionLocal
    return SessionLocal()


def get_async_db_session():
    """Get async database session for task execution."""
    from app.db.session import AsyncSessionLocal
    return AsyncSessionLocal()


async def update_document_status(
    document_id: str,
    status: DocumentStatus,
    extracted_text: Optional[str] = None,
    analysis_result: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
    progress: Optional[int] = None
):
    """Update document status in database."""
    from sqlalchemy import select
    from app.models.document import Document
    
    async with get_async_db_session() as db:
        stmt = select(Document).where(Document.id == document_id)
        result = await db.execute(stmt)
        document = result.scalar_one_or_none()
        
        if document:
            document.status = status
            document.updated_at = datetime.utcnow()
            
            if extracted_text is not None:
                document.extracted_text = extracted_text
            if analysis_result is not None:
                document.analysis_result = analysis_result
            if error_message:
                document.error_message = error_message
            if progress is not None:
                document.progress = progress
            
            await db.commit()


def validate_file_size(file_path: str) -> bool:
    """Validate file size is within limits."""
    try:
        size = os.path.getsize(file_path)
        return size <= MAX_FILE_SIZE_BYTES
    except Exception:
        return False


def detect_document_type(file_path: str) -> DocumentType:
    """Detect document type from file extension."""
    ext = os.path.splitext(file_path)[1].lower()
    
    type_mapping = {
        ".pdf": DocumentType.PDF,
        ".docx": DocumentType.DOCX,
        ".doc": DocumentType.DOCX,
        ".txt": DocumentType.TEXT,
        ".md": DocumentType.MARKDOWN,
        ".html": DocumentType.HTML,
        ".htm": DocumentType.HTML,
        ".json": DocumentType.JSON,
        ".csv": DocumentType.CSV,
    }
    
    return type_mapping.get(ext, DocumentType.UNKNOWN)


# ==================== Extraction Functions ====================

def extract_pdf_text(file_path: str) -> str:
    """Extract text from PDF file."""
    try:
        import PyPDF2
        
        text = ""
        with open(file_path, "rb") as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(pdf_reader.pages):
                text += f"\n--- Page {page_num + 1} ---\n"
                text += page.extract_text() or ""
        
        return text.strip()
    except Exception as exc:
        logger.error(f"PDF extraction failed: {exc}")
        raise


def extract_docx_text(file_path: str) -> str:
    """Extract text from DOCX file."""
    try:
        from docx import Document
        
        doc = Document(file_path)
        text = []
        
        for para in doc.paragraphs:
            text.append(para.text)
        
        # Extract tables
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text for cell in row.cells]
                text.append(" | ".join(row_text))
        
        return "\n".join(text)
    except Exception as exc:
        logger.error(f"DOCX extraction failed: {exc}")
        raise


def extract_text_file(file_path: str) -> str:
    """Extract text from plain text file."""
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except UnicodeDecodeError:
        # Try with different encoding
        with open(file_path, "r", encoding="latin-1") as file:
            return file.read()
    except Exception as exc:
        logger.error(f"Text extraction failed: {exc}")
        raise


# ==================== Document Processing Tasks ====================

@shared_task(
    bind=True,
    queue=QUEUE_DOCUMENTS,
    max_retries=3,
    default_retry_delay=30,
    time_limit=600,  # 10 minutes
    soft_time_limit=540,  # 9 minutes
)
def process_document_task(
    self,
    document_id: str,
    file_path: str,
    user_id: str,
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Main document processing task that extracts and analyzes documents.
    
    Args:
        self: Celery task instance
        document_id: Unique document ID
        file_path: Path to the document file
        user_id: User ID who uploaded the document
        options: Processing options (extract_text, analyze, etc.)
        
    Returns:
        dict: Processing results
    """
    logger.info(f"Starting document processing for {document_id}")
    options = options or {}
    
    # Validate file
    if not os.path.exists(file_path):
        error_msg = f"File not found: {file_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)
    
    if not validate_file_size(file_path):
        error_msg = f"File exceeds maximum size of {MAX_FILE_SIZE_MB}MB"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Update status to processing
    try:
        asyncio.run(update_document_status(
            document_id=document_id,
            status=DocumentStatus.PROCESSING,
            progress=10
        ))
    except Exception as e:
        logger.warning(f"Failed to update initial status: {e}")
    
    try:
        # Detect document type
        doc_type = detect_document_type(file_path)
        logger.info(f"Detected document type: {doc_type}")
        
        self.update_state(
            state="PROGRESS",
            meta={"progress": 20, "message": "Extracting text..."}
        )
        
        # Extract text based on document type
        extracted_text = extract_text_task.run(
            document_id=document_id,
            file_path=file_path,
            doc_type=doc_type.value
        )
        
        self.update_state(
            state="PROGRESS",
            meta={"progress": 50, "message": "Text extracted, analyzing..."}
        )
        
        # Analyze if requested
        analysis_result = None
        if options.get("analyze", True):
            analysis_result = analyze_document_task.run(
                document_id=document_id,
                text=extracted_text,
                analysis_type=options.get("analysis_type", "summary")
            )
        
        self.update_state(
            state="PROGRESS",
            meta={"progress": 90, "message": "Finalizing..."}
        )
        
        # Compile results
        result = {
            "document_id": document_id,
            "document_type": doc_type.value,
            "file_path": file_path,
            "text_length": len(extracted_text),
            "extracted_text": extracted_text[:1000] + "..." if len(extracted_text) > 1000 else extracted_text,
            "analysis": analysis_result,
            "processed_at": datetime.utcnow().isoformat(),
        }
        
        # Update status to completed
        try:
            asyncio.run(update_document_status(
                document_id=document_id,
                status=DocumentStatus.COMPLETED,
                extracted_text=extracted_text,
                analysis_result=analysis_result,
                progress=100
            ))
        except Exception as e:
            logger.warning(f"Failed to update completion status: {e}")
        
        logger.info(f"Document processing completed for {document_id}")
        return result
        
    except SoftTimeLimitExceeded:
        error_msg = "Document processing exceeded time limit"
        logger.error(f"{error_msg} for {document_id}")
        
        try:
            asyncio.run(update_document_status(
                document_id=document_id,
                status=DocumentStatus.FAILED,
                error_message=error_msg,
                progress=0
            ))
        except Exception as e:
            logger.warning(f"Failed to update failure status: {e}")
        
        raise self.retry(exc=Exception(error_msg), countdown=30)
        
    except Exception as exc:
        logger.exception(f"Document processing failed for {document_id}: {exc}")
        
        try:
            asyncio.run(update_document_status(
                document_id=document_id,
                status=DocumentStatus.FAILED,
                error_message=str(exc),
                progress=0
            ))
        except Exception as e:
            logger.warning(f"Failed to update failure status: {e}")
        
        # Retry logic
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))
        else:
            raise MaxRetriesExceededError(f"Failed after {self.max_retries} retries")


@shared_task(
    bind=True,
    queue=QUEUE_DOCUMENTS,
    max_retries=2,
    default_retry_delay=10,
    time_limit=300,
)
def extract_text_task(
    self,
    document_id: str,
    file_path: str,
    doc_type: str
) -> str:
    """
    Extract text from a document file.
    
    Args:
        self: Celery task instance
        document_id: Document ID for tracking
        file_path: Path to the document file
        doc_type: Document type
        
    Returns:
        str: Extracted text content
    """
    logger.info(f"Extracting text from {file_path} (type: {doc_type})")
    
    try:
        if doc_type == DocumentType.PDF.value:
            text = extract_pdf_text(file_path)
        elif doc_type == DocumentType.DOCX.value:
            text = extract_docx_text(file_path)
        elif doc_type in [DocumentType.TEXT.value, DocumentType.MARKDOWN.value, DocumentType.HTML.value]:
            text = extract_text_file(file_path)
        else:
            # Try generic text extraction
            text = extract_text_file(file_path)
        
        logger.info(f"Extracted {len(text)} characters from {document_id}")
        return text
        
    except Exception as exc:
        logger.exception(f"Text extraction failed: {exc}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=10)
        raise


@shared_task(
    bind=True,
    queue=QUEUE_DOCUMENTS,
    max_retries=2,
    default_retry_delay=10,
    time_limit=300,
)
def analyze_document_task(
    self,
    document_id: str,
    text: str,
    analysis_type: str = "summary"
) -> Dict[str, Any]:
    """
    Analyze document content.
    
    Args:
        self: Celery task instance
        document_id: Document ID for tracking
        text: Document text content
        analysis_type: Type of analysis (summary, keywords, sentiment, entities)
        
    Returns:
        dict: Analysis results
    """
    logger.info(f"Analyzing document {document_id} (type: {analysis_type})")
    
    try:
        result = {}
        
        if analysis_type == "summary":
            # Generate summary (mock implementation)
            sentences = text.split(".")
            summary = ". ".join(sentences[:3]) + "." if len(sentences) > 3 else text
            result = {
                "summary": summary,
                "original_length": len(text),
                "summary_length": len(summary),
            }
            
        elif analysis_type == "keywords":
            # Extract keywords (simple implementation)
            import re
            from collections import Counter
            
            words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
            common_words = {"this", "that", "with", "from", "they", "have", "were", "been"}
            words = [w for w in words if w not in common_words]
            keywords = Counter(words).most_common(10)
            
            result = {
                "keywords": [{"word": word, "count": count} for word, count in keywords],
                "total_words": len(words),
            }
            
        elif analysis_type == "sentiment":
            # Mock sentiment analysis
            result = {
                "sentiment": "neutral",
                "confidence": 0.75,
                "positive_words": 0,
                "negative_words": 0,
            }
            
        elif analysis_type == "entities":
            # Mock entity extraction
            result = {
                "entities": [],
                "entity_count": 0,
            }
        
        result["analysis_type"] = analysis_type
        result["document_id"] = document_id
        result["analyzed_at"] = datetime.utcnow().isoformat()
        
        return result
        
    except Exception as exc:
        logger.exception(f"Document analysis failed: {exc}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=10)
        raise


@shared_task(
    queue=QUEUE_DOCUMENTS,
    time_limit=600,
)
def batch_process_documents(
    document_ids: List[str],
    user_id: str,
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Process multiple documents in batch.
    
    Args:
        document_ids: List of document IDs to process
        user_id: User ID
        options: Processing options
        
    Returns:
        dict: Batch processing results
    """
    logger.info(f"Starting batch processing for {len(document_ids)} documents")
    
    from sqlalchemy import select
    from app.models.document import Document
    
    results = []
    errors = []
    
    db = get_db_session()
    
    try:
        for doc_id in document_ids:
            try:
                # Get document from database
                stmt = select(Document).where(Document.id == doc_id)
                doc_result = db.execute(stmt)
                document = doc_result.scalar_one_or_none()
                
                if not document:
                    errors.append({"document_id": doc_id, "error": "Document not found"})
                    continue
                
                # Process document
                result = process_document_task.run(
                    document_id=doc_id,
                    file_path=document.file_path,
                    user_id=user_id,
                    options=options
                )
                
                results.append({
                    "document_id": doc_id,
                    "status": "success",
                    "result": result
                })
                
            except Exception as exc:
                logger.error(f"Failed to process document {doc_id}: {exc}")
                errors.append({"document_id": doc_id, "error": str(exc)})
        
        return {
            "total": len(document_ids),
            "successful": len(results),
            "failed": len(errors),
            "results": results,
            "errors": errors,
        }
        
    finally:
        db.close()


# ==================== Scheduled Tasks ====================

@celery_app.task(queue=QUEUE_DOCUMENTS)
def cleanup_processed_files(days: int = 7) -> Dict[str, int]:
    """
    Cleanup old processed files from storage.
    
    Args:
        days: Number of days to keep files
        
    Returns:
        dict: Cleanup statistics
    """
    from datetime import timedelta
    import glob
    
    logger.info(f"Starting cleanup of files older than {days} days")
    
    upload_dir = os.getenv("UPLOAD_DIR", "/tmp/uploads")
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    deleted_count = 0
    error_count = 0
    
    try:
        for file_path in glob.glob(os.path.join(upload_dir, "*")):
            try:
                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                if file_mtime < cutoff_time:
                    os.remove(file_path)
                    deleted_count += 1
            except Exception as exc:
                logger.error(f"Failed to delete {file_path}: {exc}")
                error_count += 1
        
        logger.info(f"Cleaned up {deleted_count} files, {error_count} errors")
        return {"deleted": deleted_count, "errors": error_count}
        
    except Exception as exc:
        logger.exception(f"Cleanup failed: {exc}")
        raise


@celery_app.task(queue=QUEUE_DOCUMENTS)
def health_check_documents() -> Dict[str, Any]:
    """
    Health check task for document processing queue.
    
    Returns:
        dict: Health status
    """
    return {
        "status": "healthy",
        "queue": QUEUE_DOCUMENTS,
        "timestamp": datetime.utcnow().isoformat(),
    }
