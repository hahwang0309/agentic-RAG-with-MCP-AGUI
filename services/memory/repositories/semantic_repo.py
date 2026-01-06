
"""
Semantic Memory Repository (PostgreSQL)
Part-9: Long-term storage of facts and knowledge
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
from services.memory.models import SemanticMemory as SemanticMemoryModel
import logging

logger = logging.getLogger(__name__)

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
            memory = SemanticMemoryModel(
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
            query = db.query(SemanticMemoryModel).filter(
                SemanticMemoryModel.user_id == user_id,
                SemanticMemoryModel.importance >= min_importance
            )

            if memory_type:
                query = query.filter(SemanticMemoryModel.memory_type == memory_type)

            memories = query.order_by(
                SemanticMemoryModel.importance.desc(),
                SemanticMemoryModel.created_at.desc()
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
