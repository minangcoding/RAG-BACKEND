from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi


from app.config import settings
from app.database import test_database_connection

from app.auth.routes import router as auth_router
from app.documents.routes import router as documents_router
from app.ai.routes import router as ai_router
from app.lessons_learned.routes import router as lessons_learned_router
from app.courses.routes import router as courses_router


app = FastAPI(
    title="Kios K API",
    description="AI E-learning & Knowledge Hub Backend API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health Check"])
def root():
    return {
        "success": True,
        "message": "Kios K API is running",
        "data": {
            "app_name": settings.APP_NAME,
            "environment": settings.APP_ENV,
            "swagger": "/docs"
        }
    }


@app.get("/health", tags=["Health Check"])
def health_check():
    return {
        "success": True,
        "message": "Backend is healthy",
        "data": {
            "status": "ok"
        }
    }


@app.get("/health/database", tags=["Health Check"])
def database_health_check():
    try:
        test_database_connection()
        return {
            "success": True,
            "message": "Database connection is healthy",
            "data": {
                "database": "connected"
            }
        }
    except Exception as error:
        return {
            "success": False,
            "message": "Database connection failed",
            "data": {
                "error": str(error)
            }
        }


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="Kios K API",
        version="1.0.0",
        description="AI E-learning & Knowledge Hub Backend API",
        routes=app.routes,
    )

    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }

    for path in openapi_schema["paths"].values():
        for operation in path.values():
            operation.setdefault("security", [{"BearerAuth": []}])

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(ai_router)
app.include_router(lessons_learned_router)
app.include_router(courses_router)
