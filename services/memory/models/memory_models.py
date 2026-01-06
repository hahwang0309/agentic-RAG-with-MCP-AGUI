"""
Database Models for Memory Service
Part-9: Agentic Memory - All memory types
"""
from sqlalchemy import Column, String, Float, Integer, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import uuid

Base = declarative_base()


class Conversation(Base):
    """
    대화 테이블
    Part-9: Episodic Memory의 기반
    """
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(255), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    meta_info = Column(JSON, default=dict)

    def __repr__(self):
        return f"<Conversation(id={self.id}, user_id={self.user_id})>"


class Message(Base):
    """
    메시지 테이블
    Part-9: Episodic Memory - 대화 이력 저장
    """
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(String(36), nullable=False, index=True)
    role = Column(String(50), nullable=False)  # user, assistant, system, tool
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    meta_info = Column(JSON, default=dict)

    def __repr__(self):
        return f"<Message(id={self.id}, role={self.role})>"


class SemanticMemory(Base):
    """
    Semantic Memory 테이블
    Part-9: Long-term Semantic Memory - 사실과 지식 저장
    """
    __tablename__ = "semantic_memories"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(255), nullable=False, index=True)
    content = Column(Text, nullable=False)
    memory_type = Column(String(50), default="fact")  # fact, preference, knowledge
    importance = Column(Float, default=0.5)
    confidence = Column(Float, default=0.8)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    accessed_count = Column(Integer, default=0)
    last_accessed = Column(DateTime)
    meta_info = Column(JSON, default=dict)

    def __repr__(self):
        return f"<SemanticMemory(id={self.id}, type={self.memory_type})>"


class ProceduralMemory(Base):
    """
    Procedural Memory 테이블
    Part-9: Long-term Procedural Memory - 행동 패턴과 규칙
    """
    __tablename__ = "procedural_memories"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(255), index=True)  # NULL for system-wide rules
    agent_name = Column(String(255), index=True)
    instruction = Column(Text, nullable=False)
    priority = Column(Integer, default=0)
    enabled = Column(Integer, default=1)  # Boolean as int for compatibility
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    meta_info = Column(JSON, default=dict)

    def __repr__(self):
        return f"<ProceduralMemory(agent={self.agent_name}, priority={self.priority})>"