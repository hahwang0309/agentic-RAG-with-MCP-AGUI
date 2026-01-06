
"""
Memory Service Logic
Business logic for handling different memory types
"""
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from services.memory.repositories.short_term_repo import ShortTermMemory
from services.memory.repositories.episodic_repo import EpisodicMemory
from services.memory.repositories.semantic_repo import SemanticMemoryManager
from services.memory.repositories.procedural_repo import ProceduralMemoryManager

logger = logging.getLogger(__name__)

class MemoryService:
    """
    Memory Service
    Coordinator for different memory types
    """
    def __init__(self, db: Session):
        self.db = db

    async def recall(
        self,
        user_id: str,
        conversation_id: str = None,
        memory_type: str = "episodic"
    ) -> Dict[str, Any]:
        """
        Recall memories based on type
        """
        try:
            memories = []
            
            if memory_type == "episodic":
                if conversation_id:
                    memories = EpisodicMemory.recall_conversation(self.db, conversation_id)
                else:
                    memories = EpisodicMemory.get_user_conversations(self.db, user_id)
                    
            elif memory_type == "semantic":
                memories = SemanticMemoryManager.recall_facts(self.db, user_id)
                
            elif memory_type == "procedural":
                # Assuming 'supervisor' as default agent name for now
                memories = ProceduralMemoryManager.get_instructions(self.db, "supervisor", user_id)
                
            return {
                "success": True,
                "memories": memories,
                "count": len(memories)
            }
            
        except Exception as e:
            logger.error(f"❌ Error in MemoryService recall: {str(e)}")
            return {"success": False, "error": str(e), "memories": []}

    async def store(
        self,
        user_id: str,
        data: Dict[str, Any],
        memory_type: str = "episodic"
    ) -> bool:
        """
        Store memories
        """
        try:
            if memory_type == "episodic":
                return EpisodicMemory.store_messages(
                    self.db,
                    user_id,
                    data.get("conversation_id"),
                    data.get("messages", [])
                )
            
            # Additional types...
            return False
            
        except Exception as e:
            logger.error(f"❌ Error in MemoryService store: {str(e)}")
            return False
