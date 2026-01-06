"""
Gateway Service - API Entry Point
Part-1: Perception (시스템 진입점)
모든 외부 요청을 받아 적절한 서비스로 라우팅
"""
from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import httpx
import jwt
import redis.asyncio as redis
from datetime import datetime, timedelta
import logging
import sys
import os
from contextlib import asynccontextmanager

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from shared.config.settings import settings
from shared.models.base import Message

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Security
security = HTTPBearer()

# Redis client for rate limiting and caching
redis_client: Optional[redis.Redis] = None


# ============================================================================
# Application Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    global redis_client

    # Startup
    try:
        redis_client = await redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=settings.REDIS_MAX_CONNECTIONS
        )
        logger.info("✅ Gateway Service started successfully")
        logger.info(f"🔗 Connected to Redis at {settings.REDIS_URL}")
        logger.info(f"🎯 Orchestration Service at {settings.ORCHESTRATION_URL}")
    except Exception as e:
        logger.error(f"❌ Failed to connect to Redis: {str(e)}")
        redis_client = None

    yield

    # Shutdown
    if redis_client:
        await redis_client.close()
        logger.info("Gateway Service shut down")


app = FastAPI(
    title="Agentic RAG Gateway",
    description="API Gateway for MCP-based Multi-Agentic RAG System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 제한 필요
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Request/Response Models
# ============================================================================

class QueryRequest(BaseModel):
    """사용자 쿼리 요청"""
    query: str
    user_id: str
    conversation_id: Optional[str] = None
    metadata: Dict[str, Any] = {}

    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the key concepts in Part-10 about Agentic RAG?",
                "user_id": "user_123",
                "metadata": {"source": "web_ui"}
            }
        }


class QueryResponse(BaseModel):
    """쿼리 응답"""
    query_id: str
    answer: str
    conversation_id: str
    retrieved_documents: list
    reasoning_steps: list
    confidence_score: float
    processing_time: float


class LoginRequest(BaseModel):
    """로그인 요청"""
    username: str
    password: str


class AuthToken(BaseModel):
    """인증 토큰"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ============================================================================
# Authentication & Authorization
# ============================================================================

def create_access_token(data: dict) -> str:
    """JWT 액세스 토큰 생성"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """JWT 토큰 검증"""
    try:
        token = credentials.credentials
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )


# ============================================================================
# Rate Limiting
# ============================================================================

async def check_rate_limit(
    user_id: str,
    limit: int = None,
    window: int = None
) -> bool:
    """
    Redis 기반 Rate Limiting
    시스템 보호를 위한 요청 제한
    """
    if not redis_client:
        logger.warning("⚠️ Redis not available, skipping rate limit")
        return True

    limit = limit or settings.RATE_LIMIT_PER_MINUTE
    window = window or settings.RATE_LIMIT_WINDOW

    key = f"rate_limit:{user_id}"

    try:
        current = await redis_client.get(key)

        if current is None:
            await redis_client.setex(key, window, 1)
            return True

        if int(current) >= limit:
            logger.warning(f"⚠️ Rate limit exceeded for user {user_id}")
            return False

        await redis_client.incr(key)
        return True

    except Exception as e:
        logger.error(f"❌ Rate limit check error: {str(e)}")
        return True  # Fail open


# ============================================================================
# Health & Status Endpoints
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Agentic RAG Gateway",
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """
    상세 Health Check
    모든 의존성 서비스 상태 확인
    """
    redis_status = "connected" if redis_client else "disconnected"

    # Check orchestration service
    orchestration_status = "unknown"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{settings.ORCHESTRATION_URL}/health")
            orchestration_status = "healthy" if response.status_code == 200 else "unhealthy"
    except:
        orchestration_status = "unreachable"

    # Check memory service
    memory_status = "unknown"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{settings.MEMORY_SERVICE_URL}/health")
            memory_status = "healthy" if response.status_code == 200 else "unhealthy"
    except:
        memory_status = "unreachable"

    overall_healthy = all([
        redis_status == "connected",
        orchestration_status == "healthy"
    ])

    return {
        "service": "Gateway",
        "status": "healthy" if overall_healthy else "degraded",
        "dependencies": {
            "redis": redis_status,
            "orchestration": orchestration_status,
            "memory": memory_status
        },
        "timestamp": datetime.utcnow().isoformat()
    }


# ============================================================================
# Authentication Endpoints
# ============================================================================

@app.post("/api/v1/auth/login", response_model=AuthToken)
async def login(request: LoginRequest):
    """
    로그인 endpoint
    실제 프로덕션에서는 proper user authentication 구현 필요
    """
    # Simplified authentication - replace with real auth in production
    if request.username and request.password:
        token_data = {
            "username": request.username,
            "user_id": f"user_{request.username}",
            "sub": request.username
        }
        access_token = create_access_token(token_data)

        logger.info(f"✅ User logged in: {request.username}")

        return AuthToken(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.JWT_EXPIRATION_MINUTES * 60
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials"
    )


# ============================================================================
# Main Query Endpoint
# ============================================================================

@app.post("/api/v1/query", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    token_payload: Dict = Depends(verify_token)
):
    """
    메인 쿼리 처리 endpoint
    Part-1: Perception - 시스템으로의 진입점
    Orchestration Service로 라우팅
    """
    start_time = datetime.utcnow()

    # Validate user_id matches token
    if request.user_id != token_payload.get("user_id"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User ID mismatch"
        )

    # Check rate limit
    if not await check_rate_limit(request.user_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )

    logger.info(f"📥 Query received from {request.user_id}: {request.query[:100]}...")

    # Forward to orchestration service
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{settings.ORCHESTRATION_URL}/process",
                json=request.dict()
            )
            response.raise_for_status()
            result = response.json()

        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        result["processing_time"] = processing_time

        logger.info(
            f"✅ Query processed successfully for {request.user_id} "
            f"in {processing_time:.2f}s"
        )

        return result

    except httpx.HTTPStatusError as e:
        logger.error(f"❌ HTTP error from orchestration: {e.response.status_code}")
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Orchestration service error: {e.response.text}"
        )
    except httpx.TimeoutException:
        logger.error("❌ Timeout communicating with orchestration service")
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Request timeout"
        )
    except Exception as e:
        logger.error(f"❌ Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


# ============================================================================
# Conversation Management Endpoints
# ============================================================================

@app.get("/api/v1/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    token_payload: Dict = Depends(verify_token)
):
    """대화 이력 조회"""
    user_id = token_payload.get("user_id")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.MEMORY_SERVICE_URL}/conversations/{conversation_id}",
                params={"user_id": user_id}
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as e:
        logger.error(f"❌ Error fetching conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service unavailable"
        )


@app.get("/api/v1/sessions")
async def list_sessions(token_payload: Dict = Depends(verify_token)):
    """현재 사용자의 모든 세션 목록"""
    user_id = token_payload.get("user_id")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.MEMORY_SERVICE_URL}/sessions",
                params={"user_id": user_id}
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as e:
        logger.error(f"❌ Error fetching sessions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service unavailable"
        )


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """전역 예외 핸들러"""
    logger.error(f"❌ Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level=settings.LOG_LEVEL.lower()
    )