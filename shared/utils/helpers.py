"""
Shared Utility Functions
모든 서비스에서 사용하는 공통 헬퍼 함수
"""
import asyncio
from typing import List, Dict, Any, TypeVar, Callable
from functools import wraps
import logging
from datetime import datetime, timedelta
import hashlib
import json
import re

T = TypeVar('T')

logger = logging.getLogger(__name__)


# ============================================================================
# Retry & Resilience (Part-8: Multi-Agent System의 Reliability)
# ============================================================================

def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """
    비동기 함수 재시도 데코레이터
    Part-8: Multi-Agent 시스템의 안정성 확보
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        wait_time = delay * (2 ** attempt)  # Exponential backoff
                        logger.warning(
                            f"Attempt {attempt + 1} failed for {func.__name__}: {str(e)}. "
                            f"Retrying in {wait_time}s..."
                        )
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(f"All {max_retries} attempts failed for {func.__name__}")
            raise last_exception
        return wrapper
    return decorator


# ============================================================================
# Text Processing (Part-10: RAG Document Processing)
# ============================================================================

def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
    """
    텍스트를 청크로 분할
    Part-10: RAG의 Document Preprocessing
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        # 문장 경계에서 끊기
        if end < len(text):
            last_period = chunk.rfind('.')
            last_newline = chunk.rfind('\n')
            break_point = max(last_period, last_newline)

            if break_point > chunk_size // 2:
                chunk = chunk[:break_point + 1]
                end = start + break_point + 1

        chunks.append(chunk.strip())
        start = end - chunk_overlap

    return chunks


def calculate_relevance_score(query: str, document: str) -> float:
    """
    간단한 관련성 점수 계산
    Part-10: RAG Relevance Scoring
    실제 프로덕션에서는 reranking 모델 사용
    """
    query_words = set(query.lower().split())
    doc_words = set(document.lower().split())

    if not query_words:
        return 0.0

    intersection = query_words.intersection(doc_words)
    return len(intersection) / len(query_words)


def clean_text(text: str) -> str:
    """텍스트 정제"""
    # 여러 공백을 하나로
    text = re.sub(r'\s+', ' ', text)
    # 특수문자 정리
    text = re.sub(r'[^\w\s.,!?-]', '', text)
    return text.strip()


# ============================================================================
# Memory Management (Part-9: Agentic Memory)
# ============================================================================

def format_conversation_history(
    messages: List[Dict[str, str]],
    max_messages: int = 10
) -> str:
    """
    대화 이력을 텍스트로 포맷팅
    Part-9: Short-term Memory 구현
    """
    recent_messages = messages[-max_messages:]
    formatted = []

    for msg in recent_messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        formatted.append(f"{role.upper()}: {content}")

    return "\n\n".join(formatted)


class TokenBudget:
    """
    토큰 예산 관리
    Part-9: Context Window Management
    """
    def __init__(self, max_tokens: int = 8000):
        self.max_tokens = max_tokens
        self.used_tokens = 0

    def estimate_tokens(self, text: str) -> int:
        """대략적인 토큰 수 추정 (1 token ≈ 4 chars)"""
        return len(text) // 4

    def can_add(self, text: str) -> bool:
        """텍스트를 추가할 수 있는지 확인"""
        estimated = self.estimate_tokens(text)
        return (self.used_tokens + estimated) <= self.max_tokens

    def add(self, text: str) -> bool:
        """텍스트를 예산에 추가"""
        estimated = self.estimate_tokens(text)
        if self.can_add(text):
            self.used_tokens += estimated
            return True
        return False

    def reset(self):
        """토큰 카운터 리셋"""
        self.used_tokens = 0

    @property
    def remaining(self) -> int:
        """남은 토큰 예산"""
        return self.max_tokens - self.used_tokens


# ============================================================================
# Caching & Performance
# ============================================================================

def generate_cache_key(data: Dict[str, Any]) -> str:
    """딕셔너리에서 일관된 캐시 키 생성"""
    sorted_json = json.dumps(data, sort_keys=True)
    return hashlib.sha256(sorted_json.encode()).hexdigest()


def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """문자열을 지정된 길이로 자르기"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


# ============================================================================
# Validation Helpers
# ============================================================================

def is_valid_uuid(uuid_string: str) -> bool:
    """UUID 유효성 검사"""
    import uuid
    try:
        uuid.UUID(uuid_string)
        return True
    except (ValueError, AttributeError):
        return False


def sanitize_input(text: str, max_length: int = 10000) -> str:
    """사용자 입력 정제"""
    # 길이 제한
    text = text[:max_length]
    # 위험한 문자 제거
    text = re.sub(r'[<>\"\'%;()&+]', '', text)
    return text.strip()


# ============================================================================
# Timing & Metrics
# ============================================================================

class Timer:
    """실행 시간 측정"""
    def __init__(self):
        self.start_time = None
        self.end_time = None

    def __enter__(self):
        self.start_time = datetime.utcnow()
        return self

    def __exit__(self, *args):
        self.end_time = datetime.utcnow()

    @property
    def elapsed(self) -> float:
        """경과 시간 (초)"""
        if self.end_time and self.start_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


def format_elapsed_time(seconds: float) -> str:
    """경과 시간을 읽기 쉬운 형식으로"""
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.2f}s"
    else:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{int(minutes)}m {remaining_seconds:.0f}s"