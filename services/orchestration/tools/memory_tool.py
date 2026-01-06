
"""
Memory Tool
Wrapper for Memory Management (Memory Service)
"""
from typing import List, Dict
import httpx
import logging
from shared.config.settings import settings

logger = logging.getLogger(__name__)

class MemoryTool:
    """Wrapper for Memory Management (Memory Service)"""
    
    @staticmethod
    async def recall(user_id: str, conversation_id: str) -> List[Dict]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{settings.MEMORY_SERVICE_URL}/recall",
                    params={
                        "user_id": user_id,
                        "conversation_id": conversation_id,
                        "memory_type": "episodic",
                        "limit": 5
                    }
                )
                if response.status_code == 200:
                    return response.json().get("memories", [])
                return []
        except Exception as e:
            logger.warning(f"Failed to recall memory: {str(e)}")
            return []
