"""
Memory Service - Agentic Memory Implementation
Part-9: Complete implementation of all memory types

Memory Types:
1. Short-term Memory (Redis) - Working memory
2. Episodic Memory (PostgreSQL) - Conversation history
3. Semantic Memory (PostgreSQL + Vector DB) - Facts and knowledge
4. Procedural Memory (PostgreSQL) - Instructions and rules
"""
from fastapi import FastAPI, HTTPException, Query as FastAPIQuery
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
import logging
import sys
import os
from uuid import uuid4

# Database imports
from sqlalchemy import create_engine, select, and_, or_
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
import redis.asyncio as redis

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from shared.config.settings import settings
from shared.models.base import Memory, MemoryType, Message as SharedMessage
from models import Base, Conversation, Message, SemanticMemory, ProceduralMemory

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Database connection
engine = None
SessionLocal = None
redis_client: Optional[redis.Redis] = None


# ============================================================================
# Application Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    global engine, SessionLocal, redis_client

    # Startup
    try:
        # Initialize PostgreSQL
        engine = create_engine(
            settings.DATABASE_URL,
            pool_size=settings.DATABASE_POOL_SIZE,
            max_overflow=settings.DATABASE_MAX_OVERFLOW,
            pool_pre_ping=True
        )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        # Create tables
        Base.metadata.create_all(bind=engine)

        # Initialize Redis
        redis_client = await redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=settings.REDIS_MAX_CONNECTIONS
        )

        logger.info("✅ Memory Service started successfully")
        logger.info(f"🗄️  PostgreSQL: {settings.DATABASE_URL.split('@')[1]}")
        logger.info(f"🔴 Redis: {settings.REDIS_URL}")

    except Exception as e:
        logger.error(f"❌ Failed to initialize Memory Service: {str(e)}")
        raise

    yield

    # Shutdown
    if redis_client:
        await redis_client.close()
    if engine:
        engine.dispose()
    logger.info("Memory Service shut down")


app = FastAPI(
    title="Agentic RAG Memory Service",
    description="Memory Management - Part-9 Implementation",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================================
# Request/Response Models
# ============================================================================

class StoreMessageRequest(BaseModel):
    """메시지 저장 요청"""
    user_id: str
    conversation_id: str
    messages: List[Dict[str, str]]  # [{"role": "user", "content": "..."}]


class RecallRequest(BaseModel):
    """메모리 조회 요청"""
    user_id: str
    conversation_id: Optional[str] = None
    memory_type: str = "episodic"  # episodic, semantic, procedural
    limit: int = 10


class SemanticMemoryRequest(BaseModel):
    """Semantic Memory 저장 요청"""
    user_id: str
    content: str
    memory_type: str = "fact"  # fact, preference, knowledge
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class ProceduralMemoryRequest(BaseModel):
    """Procedural Memory 저장 요청"""
    user_id: Optional[str] = None  # NULL for system-wide
    agent_name: str
    instruction: str
    priority: int = 0


# ============================================================================
# Database Helpers
# ============================================================================

def get_db() -> Session:
    """Get database session"""
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()


# ============================================================================
# Short-term Memory (Redis) - Part-9
# ============================================================================

class ShortTermMemory:
    """
    Short-term Memory using Redis
    Part-9: Working memory for current session
    """

    @staticmethod
    async def store_session_context(
        user_id: str,
        conversation_id: str,
        context: Dict[str, Any]
    ) -> bool:
        """Store session context in Redis"""
        try:
            key = f"session:{user_id}:{conversation_id}"
            await redis_client.setex(
                key,
                settings.SHORT_TERM_MEMORY_TTL,
                str(context)
            )
            logger.info(f"💾 Short-term memory stored: {key}")
            return True
        except Exception as e:
            logger.error(f"❌ Error storing short-term memory: {str(e)}")
            return False

    @staticmethod
    async def get_session_context(
        user_id: str,
        conversation_id: str
    ) -> Optional[str]:
        """Retrieve session context from Redis"""
        try:
            key = f"session:{user_id}:{conversation_id}"
            context = await redis_client.get(key)
            if context:
                logger.info(f"📖 Short-term memory retrieved: {key}")
            return context
        except Exception as e:
            logger.error(f"❌ Error retrieving short-term memory: {str(e)}")
            return None

    @staticmethod
    async def clear_session(user_id: str, conversation_id: str) -> bool:
        """Clear session context"""
        try:
            key = f"session:{user_id}:{conversation_id}"
            await redis_client.delete(key)
            logger.info(f"🗑️  Short-term memory cleared: {key}")
            return True
        except Exception as e:
            logger.error(f"❌ Error clearing short-term memory: {str(e)}")
            return False


# ============================================================================
# Episodic Memory (PostgreSQL) - Part-9
# ============================================================================

class EpisodicMemory:
    """
    Episodic Memory using PostgreSQL
    Part-9: Long-term storage of conversation history
    """

    @staticmethod
    def store_messages(
        db: Session,
        user_id: str,
        conversation_id: str,
        messages: List[Dict[str, str]]
    ) -> bool:
        """Store conversation messages"""
        try:
            # Ensure conversation exists
            conv = db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).first()

            if not conv:
                conv = Conversation(
                    id=conversation_id,
                    user_id=user_id
                )
                db.add(conv)

            # Store messages
            for msg in messages:
                message = Message(
                    conversation_id=conversation_id,
                    role=msg.get("role", "user"),
                    content=msg.get("content", ""),
                    metadata=msg.get("metadata", {})
                )
                db.add(message)

            db.commit()
            logger.info(
                f"💬 Episodic memory: Stored {len(messages)} messages "
                f"for conversation {conversation_id}"
            )
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"❌ Error storing episodic memory: {str(e)}")
            return False

    @staticmethod
    def recall_conversation(
        db: Session,
        conversation_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Recall conversation history"""
        try:
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(
                Message.timestamp.desc()
            ).limit(limit).all()

            # Reverse to get chronological order
            messages = list(reversed(messages))

            result = [
                {
                    "id": str(msg.id),
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "metadata": msg.metadata
                }
                for msg in messages
            ]

            logger.info(
                f"🧠 Episodic memory: Recalled {len(result)} messages "
                f"from conversation {conversation_id}"
            )
            return result

        except Exception as e:
            logger.error(f"❌ Error recalling episodic memory: {str(e)}")
            return []

    @staticmethod
    def get_user_conversations(
        db: Session,
        user_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get user's recent conversations"""
        try:
            conversations = db.query(Conversation).filter(
                Conversation.user_id == user_id
            ).order_by(
                Conversation.updated_at.desc()
            ).limit(limit).all()

            result = [
                {
                    "id": str(conv.id),
                    "user_id": conv.user_id,
                    "created_at": conv.created_at.isoformat(),
                    "updated_at": conv.updated_at.isoformat(),
                    "metadata": conv.metadata
                }
                for conv in conversations
            ]

            logger.info(f"📚 Retrieved {len(result)} conversations for user {user_id}")
            return result

        except Exception as e:
            logger.error(f"❌ Error getting conversations: {str(e)}")
            return []


# ============================================================================
# Semantic Memory (PostgreSQL) - Part-9
# ============================================================================

class SemanticMemoryManager:
    """
    Semantic Memory Manager
    Part-9: Long-term storage of facts and knowledge
    """

    @staticmethod
    def store_fact(
        db: Session,
        user_id: str,
        content: str,
        memory_type: str = "fact",
        importance: float = 0.5,
        confidence: float = 0.8
    ) -> bool:
        """Store semantic memory (fact/knowledge)"""
        try:
            memory = SemanticMemory(
                user_id=user_id,
                content=content,
                memory_type=memory_type,
                importance=importance,
                confidence=confidence
            )
            db.add(memory)
            db.commit()

            logger.info(
                f"📝 Semantic memory stored: type={memory_type}, "
                f"importance={importance:.2f}"
            )
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"❌ Error storing semantic memory: {str(e)}")
            return False

    @staticmethod
    def recall_facts(
        db: Session,
        user_id: str,
        memory_type: Optional[str] = None,
        min_importance: float = 0.0,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Recall semantic memories"""
        try:
            query = db.query(SemanticMemory).filter(
                SemanticMemory.user_id == user_id,
                SemanticMemory.importance >= min_importance
            )

            if memory_type:
                query = query.filter(SemanticMemory.memory_type == memory_type)

            memories = query.order_by(
                SemanticMemory.importance.desc(),
                SemanticMemory.created_at.desc()
            ).limit(limit).all()

            # Update access count
            for mem in memories:
                mem.accessed_count += 1
                mem.last_accessed = datetime.utcnow()
            db.commit()

            result = [
                {
                    "id": str(mem.id),
                    "content": mem.content,
                    "type": mem.memory_type,
                    "importance": mem.importance,
                    "confidence": mem.confidence,
                    "accessed_count": mem.accessed_count,
                    "created_at": mem.created_at.isoformat()
                }
                for mem in memories
            ]

            logger.info(
                f"🧩 Semantic memory: Recalled {len(result)} facts for user {user_id}"
            )
            return result

        except Exception as e:
            logger.error(f"❌ Error recalling semantic memory: {str(e)}")
            return []


# ============================================================================
# Procedural Memory (PostgreSQL) - Part-9
# ============================================================================

class ProceduralMemoryManager:
    """
    Procedural Memory Manager
    Part-9: Long-term storage of instructions and behavioral rules
    """

    @staticmethod
    def store_instruction(
        db: Session,
        agent_name: str,
        instruction: str,
        user_id: Optional[str] = None,
        priority: int = 0
    ) -> bool:
        """Store procedural memory (instruction/rule)"""
        try:
            memory = ProceduralMemory(
                user_id=user_id,
                agent_name=agent_name,
                instruction=instruction,
                priority=priority
            )
            db.add(memory)
            db.commit()

            logger.info(
                f"⚙️  Procedural memory stored: agent={agent_name}, "
                f"priority={priority}"
            )
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"❌ Error storing procedural memory: {str(e)}")
            return False

    @staticmethod
    def get_instructions(
        db: Session,
        agent_name: str,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get instructions for an agent"""
        try:
            # Get both system-wide and user-specific instructions
            query = db.query(ProceduralMemory).filter(
                ProceduralMemory.agent_name == agent_name,
                ProceduralMemory.enabled == 1,
                or_(
                    ProceduralMemory.user_id == user_id,
                    ProceduralMemory.user_id.is_(None)
                )
            ).order_by(ProceduralMemory.priority.desc())

            instructions = query.all()

            result = [
                {
                    "id": str(inst.id),
                    "instruction": inst.instruction,
                    "priority": inst.priority,
                    "user_specific": inst.user_id is not None,
                    "created_at": inst.created_at.isoformat()
                }
                for inst in instructions
            ]

            logger.info(
                f"📋 Procedural memory: Retrieved {len(result)} instructions "
                f"for agent {agent_name}"
            )
            return result

        except Exception as e:
            logger.error(f"❌ Error getting procedural memory: {str(e)}")
            return []


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_healthy = False
    redis_healthy = False

    # Check PostgreSQL
    try:
        db = get_db()
        db.execute(select(1))
        db_healthy = True
    except:
        pass

    # Check Redis
    try:
        await redis_client.ping()
        redis_healthy = True
    except:
        pass

    return {
        "service": "Memory",
        "status": "healthy" if (db_healthy and redis_healthy) else "degraded",
        "dependencies": {
            "postgresql": "healthy" if db_healthy else "unhealthy",
            "redis": "healthy" if redis_healthy else "unhealthy"
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/store")
async def store_messages(request: StoreMessageRequest):
    """
    Store conversation messages (Episodic Memory)
    Part-9: Episodic Memory endpoint
    """
    try:
        db = get_db()

        # Store in PostgreSQL (Long-term Episodic)
        success = EpisodicMemory.store_messages(
            db=db,
            user_id=request.user_id,
            conversation_id=request.conversation_id,
            messages=request.messages
        )

        if not success:
            raise HTTPException(status_code=500, detail="Failed to store messages")

        # Also update short-term memory (Redis)
        context = {
            "last_message": request.messages[-1] if request.messages else None,
            "message_count": len(request.messages),
            "timestamp": datetime.utcnow().isoformat()
        }
        await ShortTermMemory.store_session_context(
            user_id=request.user_id,
            conversation_id=request.conversation_id,
            context=context
        )

        return {
            "success": True,
            "conversation_id": request.conversation_id,
            "messages_stored": len(request.messages)
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error in store endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recall")
async def recall_memory(
    user_id: str = FastAPIQuery(...),
    conversation_id: Optional[str] = None,
    memory_type: str = "episodic",
    limit: int = 10
):
    """
    Recall memories
    Part-9: Unified memory recall endpoint
    """
    try:
        db = get_db()
        memories = []

        if memory_type == "episodic":
            # Recall conversation history
            if conversation_id:
                memories = EpisodicMemory.recall_conversation(
                    db=db,
                    conversation_id=conversation_id,
                    limit=limit
                )

        elif memory_type == "semantic":
            # Recall facts and knowledge
            memories = SemanticMemoryManager.recall_facts(
                db=db,
                user_id=user_id,
                limit=limit
            )

        elif memory_type == "procedural":
            # Get instructions
            agent_name = "supervisor"  # Default agent
            memories = ProceduralMemoryManager.get_instructions(
                db=db,
                agent_name=agent_name,
                user_id=user_id
            )

        elif memory_type == "short_term":
            # Get session context
            if conversation_id:
                context = await ShortTermMemory.get_session_context(
                    user_id=user_id,
                    conversation_id=conversation_id
                )
                memories = [{"context": context}] if context else []

        return {
            "memory_type": memory_type,
            "count": len(memories),
            "memories": memories
        }

    except Exception as e:
        logger.error(f"❌ Error in recall endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    user_id: str = FastAPIQuery(...)
):
    """
    Get specific conversation
    Part-9: Episodic Memory retrieval
    """
    try:
        db = get_db()
        messages = EpisodicMemory.recall_conversation(
            db=db,
            conversation_id=conversation_id,
            limit=settings.MAX_CONVERSATION_HISTORY
        )

        return {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "message_count": len(messages),
            "messages": messages
        }

    except Exception as e:
        logger.error(f"❌ Error getting conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions")
async def list_sessions(user_id: str = FastAPIQuery(...)):
    """
    List user's conversation sessions
    Part-9: Session management
    """
    try:
        db = get_db()
        conversations = EpisodicMemory.get_user_conversations(
            db=db,
            user_id=user_id,
            limit=20
        )

        return {
            "user_id": user_id,
            "count": len(conversations),
            "conversations": conversations
        }

    except Exception as e:
        logger.error(f"❌ Error listing sessions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/semantic")
async def store_semantic_memory(request: SemanticMemoryRequest):
    """
    Store semantic memory (facts, preferences, knowledge)
    Part-9: Semantic Memory endpoint
    """
    try:
        db = get_db()
        success = SemanticMemoryManager.store_fact(
            db=db,
            user_id=request.user_id,
            content=request.content,
            memory_type=request.memory_type,
            importance=request.importance,
            confidence=request.confidence
        )

        if not success:
            raise HTTPException(status_code=500, detail="Failed to store semantic memory")

        return {
            "success": True,
            "memory_type": request.memory_type,
            "importance": request.importance
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error storing semantic memory: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/procedural")
async def store_procedural_memory(request: ProceduralMemoryRequest):
    """
    Store procedural memory (instructions, rules)
    Part-9: Procedural Memory endpoint
    """
    try:
        db = get_db()
        success = ProceduralMemoryManager.store_instruction(
            db=db,
            agent_name=request.agent_name,
            instruction=request.instruction,
            user_id=request.user_id,
            priority=request.priority
        )

        if not success:
            raise HTTPException(status_code=500, detail="Failed to store procedural memory")

        return {
            "success": True,
            "agent_name": request.agent_name,
            "priority": request.priority
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error storing procedural memory: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        log_level=settings.LOG_LEVEL.lower()
    )