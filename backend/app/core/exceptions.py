"""
SynthAI Pro - Custom Exceptions Module
Custom HTTP exceptions with Thai language messages
"""

from typing import Any, Optional

from fastapi import HTTPException, status


class BaseAppException(HTTPException):
    """Base exception for all application exceptions.
    
    Attributes:
        status_code: HTTP status code
        message: Thai language message for end users
        detail: English detail for developers
        headers: Optional HTTP headers
    """
    
    def __init__(
        self,
        status_code: int,
        message: str,
        detail: Optional[str] = None,
        headers: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.detail_en = detail or message
        super().__init__(
            status_code=status_code,
            detail={"message": message, "detail": detail},
            headers=headers,
        )


# Authentication Exceptions
class AuthenticationError(BaseAppException):
    """Raised when authentication fails."""
    
    def __init__(
        self,
        message: str = "การเข้าสู่ระบบล้มเหลว",
        detail: Optional[str] = None,
        headers: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=message,
            detail=detail,
            headers=headers or {"WWW-Authenticate": "Bearer"},
        )


class AuthorizationError(BaseAppException):
    """Raised when user doesn't have permission."""
    
    def __init__(
        self,
        message: str = "คุณไม่มีสิทธิ์เข้าถึง",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            message=message,
            detail=detail,
        )


class TokenExpiredError(AuthenticationError):
    """Raised when JWT token has expired."""
    
    def __init__(
        self,
        message: str = "โทเคนหมดอายุ กรุณาเข้าสู่ระบบใหม่",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


class InvalidTokenError(AuthenticationError):
    """Raised when JWT token is invalid."""
    
    def __init__(
        self,
        message: str = "โทเคนไม่ถูกต้อง",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


# Resource Exceptions
class NotFoundError(BaseAppException):
    """Raised when a resource is not found."""
    
    def __init__(
        self,
        resource: str = "ข้อมูล",
        detail: Optional[str] = None,
    ):
        message = f"ไม่พบ{resource}ที่ต้องการ"
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message=message,
            detail=detail,
        )


class UserNotFoundError(NotFoundError):
    """Raised when a user is not found."""
    
    def __init__(self, detail: Optional[str] = None):
        super().__init__(resource="ผู้ใช้", detail=detail)


class ResourceAlreadyExistsError(BaseAppException):
    """Raised when trying to create a resource that already exists."""
    
    def __init__(
        self,
        resource: str = "ข้อมูล",
        detail: Optional[str] = None,
    ):
        message = f"{resource}นี้มีอยู่ในระบบแล้ว"
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            message=message,
            detail=detail,
        )


class DuplicateEmailError(ResourceAlreadyExistsError):
    """Raised when email already exists."""
    
    def __init__(self, detail: Optional[str] = None):
        super().__init__(resource="อีเมล", detail=detail)


# Validation Exceptions
class ValidationError(BaseAppException):
    """Raised when request validation fails."""
    
    def __init__(
        self,
        message: str = "ข้อมูลไม่ถูกต้อง",
        detail: Optional[str] = None,
        errors: Optional[list[dict]] = None,
    ):
        self.errors = errors or []
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            message=message,
            detail=detail,
        )


class InvalidInputError(BaseAppException):
    """Raised when input is invalid."""
    
    def __init__(
        self,
        message: str = "ข้อมูลที่ป้อนไม่ถูกต้อง",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            message=message,
            detail=detail,
        )


class InvalidPasswordError(InvalidInputError):
    """Raised when password doesn't meet requirements."""
    
    def __init__(
        self,
        message: str = "รหัสผ่านไม่ตรงตามเงื่อนไข",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


# Rate Limiting Exceptions
class RateLimitExceededError(BaseAppException):
    """Raised when rate limit is exceeded."""
    
    def __init__(
        self,
        message: str = "คุณส่งคำขอมากเกินไป กรุณารอสักครู่",
        detail: Optional[str] = None,
        retry_after: Optional[int] = None,
    ):
        headers = {}
        if retry_after:
            headers["Retry-After"] = str(retry_after)
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            message=message,
            detail=detail,
            headers=headers or None,
        )


# AI/LLM Exceptions
class LLMError(BaseAppException):
    """Raised when LLM API call fails."""
    
    def __init__(
        self,
        message: str = "เกิดข้อผิดพลาดในการสร้างเนื้อหา",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_502_BAD_GATEWAY,
            message=message,
            detail=detail,
        )


class LLMRateLimitError(LLMError):
    """Raised when LLM API rate limit is hit."""
    
    def __init__(
        self,
        message: str = "ระบบ AI กำลังใช้งานหนัก กรุณาลองใหม่ในภายหลัง",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


class ContentGenerationError(LLMError):
    """Raised when content generation fails."""
    
    def __init__(
        self,
        message: str = "ไม่สามารถสร้างเนื้อหาได้",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


# Database Exceptions
class DatabaseError(BaseAppException):
    """Raised when database operation fails."""
    
    def __init__(
        self,
        message: str = "เกิดข้อผิดพลาดในการเข้าถึงข้อมูล",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=message,
            detail=detail,
        )


# File Upload Exceptions
class FileUploadError(BaseAppException):
    """Raised when file upload fails."""
    
    def __init__(
        self,
        message: str = "การอัปโหลดไฟล์ล้มเหลว",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            message=message,
            detail=detail,
        )


class FileTooLargeError(FileUploadError):
    """Raised when uploaded file exceeds size limit."""
    
    def __init__(
        self,
        message: str = "ไฟล์มีขนาดใหญ่เกินไป",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


class InvalidFileTypeError(FileUploadError):
    """Raised when file type is not allowed."""
    
    def __init__(
        self,
        message: str = "ประเภทไฟล์ไม่ถูกต้อง",
        detail: Optional[str] = None,
    ):
        super().__init__(message=message, detail=detail)


# Server Exceptions
class ServerError(BaseAppException):
    """Raised when internal server error occurs."""
    
    def __init__(
        self,
        message: str = "เกิดข้อผิดพลาดภายในเซิร์ฟเวอร์",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=message,
            detail=detail,
        )


class ServiceUnavailableError(BaseAppException):
    """Raised when service is temporarily unavailable."""
    
    def __init__(
        self,
        message: str = "บริการไม่พร้อมใช้งานชั่วคราว กรุณาลองใหม่ภายหลัง",
        detail: Optional[str] = None,
    ):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            message=message,
            detail=detail,
        )


# Exception to HTTP response mapping
def get_exception_response(exc: BaseAppException) -> dict[str, Any]:
    """Convert exception to HTTP response format.
    
    Args:
        exc: Application exception
        
    Returns:
        dict: Response dictionary with message and optional details
    """
    response = {
        "success": False,
        "message": exc.message,
        "status_code": exc.status_code,
    }
    
    if hasattr(exc, "errors") and exc.errors:
        response["errors"] = exc.errors
    
    return response
