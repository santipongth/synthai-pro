"""
SynthAI Pro - Main Application Module
FastAPI application entry point with CORS, routers, and lifespan events
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.exceptions import BaseAppException, get_exception_response
from app.database import check_db_connection, close_db, init_db

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("synthai-pro")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events.
    
    Handles:
    - Database initialization
    - Connection pool setup
    - Resource cleanup on shutdown
    """
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    
    try:
        # Initialize database tables
        logger.info("Initializing database...")
        await init_db()
        
        # Check database connection
        if await check_db_connection():
            logger.info("Database connection: OK")
        else:
            logger.error("Database connection: FAILED")
            
    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise
    
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    
    try:
        # Close database connections
        await close_db()
        logger.info("Database connections closed")
        
    except Exception as e:
        logger.error(f"Shutdown error: {e}")
    
    logger.info("Application shutdown complete")


def create_application() -> FastAPI:
    """Create and configure FastAPI application.
    
    Returns:
        FastAPI: Configured application instance
    """
    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )
    
    # Add GZip compression
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Register routers
    register_routers(app)
    
    return app


def register_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers.
    
    Args:
        app: FastAPI application instance
    """
    @app.exception_handler(BaseAppException)
    async def app_exception_handler(request: Request, exc: BaseAppException):
        """Handle custom application exceptions."""
        logger.warning(
            f"Application exception: {exc.message} - {exc.detail_en}",
            extra={
                "path": request.url.path,
                "method": request.method,
                "status_code": exc.status_code,
            }
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=get_exception_response(exc),
            headers=exc.headers,
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unhandled exceptions."""
        logger.exception(
            f"Unhandled exception: {str(exc)}",
            extra={
                "path": request.url.path,
                "method": request.method,
            }
        )
        
        if settings.debug:
            # In debug mode, return detailed error
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "success": False,
                    "message": "เกิดข้อผิดพลาดภายในเซิร์ฟเวอร์",
                    "detail": str(exc),
                    "type": exc.__class__.__name__,
                },
            )
        
        # In production, return generic error
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": "เกิดข้อผิดพลาดภายในเซิร์ฟเวอร์ กรุณาลองใหม่ภายหลัง",
                "detail": "Internal server error",
            },
        )


def register_routers(app: FastAPI) -> None:
    """Register API routers."""
    from app.api.router import api_router

    api_v1_prefix = "/api/v1"

    # Health check (unauthenticated)
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "healthy",
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        }

    # Root
    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "description": settings.app_description,
            "docs": "/docs" if settings.debug else None,
            "environment": settings.environment,
        }

    # All API v1 routes
    app.include_router(api_router, prefix=api_v1_prefix)

    logger.info("Routers registered")


# Create application instance
app = create_application()


# Entry point for running with uvicorn
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
    )
