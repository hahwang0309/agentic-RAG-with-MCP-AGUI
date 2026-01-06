
"""
Memory Agent
Part-9: Specialized agent for memory management
"""
import logging
from typing import Dict, Any, Optional
from shared.config.settings import settings
from services.orchestration.tools.memory_tool import MemoryTool

logger = logging.getLogger(__name__)

class MemoryAgent:
    """
    Memory Agent
    Responsible for recalling past interactions and context
    """
    def __init__(self):
        self.name = "memory_agent"
        self.memory_tool = MemoryTool()

    async def recall(
        self, 
        user_id: str, 
        conversation_id: str,
        memory_type: str = "episodic"
    ) -> Dict[str, Any]:
        """
        Recall memories
        """
        try:
            logger.info(f"🧠 Memory Agent: Recalling {memory_type} memory for user {user_id}")
            
            result = await self.memory_tool.recall(
                user_id=user_id,
                conversation_id=conversation_id,
                memory_type=memory_type
            )
            
            memories = result.get("memories", [])
            
            logger.info(f"✅ Memory Agent: Retrieved {len(memories)} memories")
            
            return {
                "success": True,
                "memories": memories,
                "count": len(memories)
            }
            
        except Exception as e:
            logger.error(f"❌ Memory Agent failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "memories": []
            }
