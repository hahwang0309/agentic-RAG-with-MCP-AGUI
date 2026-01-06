"""
Shared Data Models
통합 개념: Part-1 (Agent 구조), Part-9 (Memory), Part-10 (RAG), Part-11 (MCP)
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Literal
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum


# ============================================================================
# Part-1: Agent 기본 구조
# ============================================================================

class MessageRole(str, Enum):
    """메시지 역할 - Part-1의 Agent Communication"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class Message(BaseModel):
    """
    메시지 모델 - Agent 간 통신의 기본 단위
    Part-1: Perception-Action cycle에서 사용
    """
    id: UUID = Field(default_factory=uuid4)
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "role": "user",
                "content": "What is the capital of France?",
                "metadata": {"source": "web_interface"}
            }
        }


class AgentState(BaseModel):
    """
    에이전트 상태 - Part-1의 Internal State
    Part-6: Agent Architectures의 Model-based Agent 구현
    """
    agent_id: str
    current_task: Optional[str] = None
    observations: List[str] = Field(default_factory=list)
    beliefs: Dict[str, Any] = Field(default_factory=dict)
    goals: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Part-9: Memory Models
# ============================================================================

class MemoryType(str, Enum):
    """메모리 타입 - Part-9의 Memory 분류"""
    SHORT_TERM = "short_term"        # Working memory (Redis)
    EPISODIC = "episodic"            # Past interactions (PostgreSQL)
    SEMANTIC = "semantic"            # Facts & knowledge (Vector DB)
    PROCEDURAL = "procedural"        # Instructions & rules (Config)


class Memory(BaseModel):
    """
    메모리 모델 - Part-9의 Agentic Memory 구현
    """
    id: UUID = Field(default_factory=uuid4)
    type: MemoryType
    content: str
    user_id: str
    conversation_id: Optional[UUID] = None
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    accessed_count: int = Field(default=0)
    last_accessed: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "type": "episodic",
                "content": "User prefers detailed technical explanations",
                "user_id": "user_123",
                "importance": 0.8
            }
        }


# ============================================================================
# Part-10: RAG Models
# ============================================================================

class QueryComplexity(str, Enum):
    """쿼리 복잡도 - Part-10의 Adaptive RAG"""
    SIMPLE = "simple"           # Direct answer possible
    MODERATE = "moderate"       # Single-hop retrieval
    COMPLEX = "complex"         # Multi-hop reasoning needed


class RetrievalStrategy(str, Enum):
    """검색 전략 - Part-10의 Retrieval Strategies"""
    DIRECT = "direct"           # No retrieval needed
    SINGLE_HOP = "single_hop"   # One retrieval pass
    MULTI_HOP = "multi_hop"     # Multiple retrieval passes
    HYBRID = "hybrid"           # Combined strategies
    GRAPH_BASED = "graph_based" # Graph traversal


class Document(BaseModel):
    """
    문서 모델 - Part-10의 RAG Document
    """
    id: UUID = Field(default_factory=uuid4)
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = None
    source: str = ""
    relevance_score: Optional[float] = None
    rerank_score: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "content": "Paris is the capital and largest city of France.",
                "source": "knowledge_base",
                "relevance_score": 0.92
            }
        }


class Query(BaseModel):
    """
    쿼리 모델 - Part-10의 Query Analysis
    """
    id: UUID = Field(default_factory=uuid4)
    text: str
    user_id: str
    conversation_id: UUID
    complexity: Optional[QueryComplexity] = None
    strategy: Optional[RetrievalStrategy] = None
    requires_retrieval: bool = True
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RAGResponse(BaseModel):
    """
    RAG 응답 모델 - Part-10의 Complete RAG Output
    """
    query_id: UUID
    answer: str
    retrieved_documents: List[Document]
    retrieval_strategy: RetrievalStrategy
    confidence_score: float = Field(ge=0.0, le=1.0)
    reasoning_steps: List[str] = Field(default_factory=list)
    reranked: bool = False
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Part-11: MCP Models
# ============================================================================

class ToolCall(BaseModel):
    """
    툴 호출 모델 - Part-11의 MCP Tool Call
    """
    id: UUID = Field(default_factory=uuid4)
    tool_name: str
    parameters: Dict[str, Any]
    result: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    success: bool = True
    error: Optional[str] = None
    execution_time: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "tool_name": "search_documents",
                "parameters": {"query": "artificial intelligence", "top_k": 5},
                "success": True
            }
        }


class MCPResource(BaseModel):
    """
    MCP 리소스 - Part-11의 MCP Resources
    """
    uri: str
    name: str
    description: str
    mime_type: str = "text/plain"
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "uri": "docs://knowledge-base/ai-agents",
                "name": "AI Agents Documentation",
                "description": "Comprehensive guide to AI agents",
                "mime_type": "text/markdown"
            }
        }


class MCPTool(BaseModel):
    """
    MCP 툴 정의 - Part-11의 MCP Tools
    """
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]

    class Config:
        json_schema_extra = {
            "example": {
                "name": "search_documents",
                "description": "Search for relevant documents",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "top_k": {"type": "integer", "default": 5}
                    }
                }
            }
        }


# ============================================================================
# Part-7, Part-8: Multi-Agent Models
# ============================================================================

class AgentHandoff(BaseModel):
    """
    에이전트 핸드오프 - Part-8의 Supervisor Pattern
    """
    from_agent: str
    to_agent: str
    task_description: str
    context: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentType(str, Enum):
    """에이전트 타입 - Part-4의 Agent Types"""
    SUPERVISOR = "supervisor"       # Coordinator
    RAG = "rag"                    # Information retrieval
    MEMORY = "memory"              # Memory management
    TOOL = "tool"                  # Tool execution
    ANALYZER = "analyzer"          # Query analysis


# ============================================================================
# Conversation Models
# ============================================================================

class Conversation(BaseModel):
    """
    대화 모델 - 전체 컨텍스트 관리
    """
    id: UUID = Field(default_factory=uuid4)
    user_id: str
    messages: List[Message] = Field(default_factory=list)
    agent_states: List[AgentState] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProcessRequest(BaseModel):
    """프로세싱 요청 모델"""
    query: str
    user_id: str
    conversation_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProcessResponse(BaseModel):
    """프로세싱 응답 모델"""
    query_id: str
    answer: str
    conversation_id: str
    retrieved_documents: List[Dict]
    reasoning_steps: List[str]
    confidence_score: float
    processing_time: Optional[float] = None