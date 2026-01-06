"""
Central Configuration Management
모든 서비스에서 공유하는 설정
"""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """
    애플리케이션 설정
    환경변수 또는 .env 파일에서 로드
    """

    # ========================================================================
    # API Keys
    # ========================================================================
    OPENAI_API_KEY: str
    ANTHROPIC_API_KEY: Optional[str] = None
    TAVILY_API_KEY: Optional[str] = None

    # ========================================================================
    # Service URLs - Microservices Architecture
    # ========================================================================
    GATEWAY_URL: str = "http://localhost:8000"
    ORCHESTRATION_URL: str = "http://localhost:8001"
    MEMORY_SERVICE_URL: str = "http://localhost:8002"
    RAG_SERVICE_URL: str = "http://localhost:8003"
    MCP_SERVER_URL: str = "http://localhost:8004"
    VECTOR_STORE_URL: str = "http://localhost:8005"

    # ========================================================================
    # Database Configuration
    # ========================================================================
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/agentic_rag"
    REDIS_URL: str = "redis://localhost:6379"

    # ========================================================================
    # Agent Configuration (Part-1, Part-6)
    # ========================================================================
    DEFAULT_MODEL: str = "gpt-4o"
    TEMPERATURE: float = 0.5
    MAX_TOKENS: int = 2000
    MAX_ITERATIONS: int = 5  # Part-6: ReAct max iterations

    # ========================================================================
    # Memory Configuration (Part-9)
    # ========================================================================
    # Short-term Memory (Redis TTL)
    SHORT_TERM_MEMORY_TTL: int = 3600  # 1 hour in seconds

    # Conversation History
    MAX_CONVERSATION_HISTORY: int = 50  # Maximum messages to keep

    # Memory Importance Threshold
    MEMORY_IMPORTANCE_THRESHOLD: float = 0.6  # Minimum importance to persist

    # ========================================================================
    # RAG Configuration (Part-10)
    # ========================================================================
    # Document Processing
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # Retrieval
    TOP_K_RETRIEVAL: int = 5  # Initial retrieval count
    RERANK_TOP_K: int = 3     # After reranking

    # Relevance Thresholds
    RELEVANCE_THRESHOLD: float = 0.7
    RERANK_THRESHOLD: float = 0.8

    # Multi-hop Configuration
    MAX_HOPS: int = 3
    HOP_SIMILARITY_THRESHOLD: float = 0.75

    # ========================================================================
    # MCP Configuration (Part-11)
    # ========================================================================
    MCP_PROTOCOL_VERSION: str = "2024-11-05"
    MCP_TRANSPORT: str = "http+sse"  # http+sse or stdio
    MCP_TIMEOUT: int = 30  # seconds

    # ========================================================================
    # Multi-Agent Configuration (Part-7, Part-8)
    # ========================================================================
    # Supervisor Pattern Settings
    MAX_AGENT_HANDOFFS: int = 5
    AGENT_TIMEOUT: int = 30  # seconds

    # Available Agents
    AVAILABLE_AGENTS: list = [
        "supervisor",
        "rag_agent",
        "memory_agent",
        "tool_agent",
        "analyzer_agent"
    ]

    # ========================================================================
    # Security Configuration
    # ========================================================================
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_WINDOW: int = 60  # seconds

    # ========================================================================
    # Logging Configuration
    # ========================================================================
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # ========================================================================
    # Performance Configuration
    # ========================================================================
    # Connection Pools
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    REDIS_MAX_CONNECTIONS: int = 50

    # Timeouts
    HTTP_TIMEOUT: int = 30
    DATABASE_TIMEOUT: int = 10

    # ========================================================================
    # Feature Flags
    # ========================================================================
    ENABLE_CACHING: bool = True
    ENABLE_METRICS: bool = True
    ENABLE_TRACING: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Settings 싱글톤 인스턴스 반환
    @lru_cache로 한 번만 생성
    """
    return Settings()


# 전역 설정 인스턴스
settings = get_settings()