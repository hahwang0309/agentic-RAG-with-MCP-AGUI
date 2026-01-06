
"""
Recall Memory Tool
Part-11: Memory retrieval tool
"""
from typing import Dict, Any, Optional
import httpx
import logging
from shared.config.settings import settings
from shared.models.base import MCPTool

logger = logging.getLogger(__name__)

class RecallMemoryTool:
    """
    MCP Tool: Recall Memory
    Part-11: Memory retrieval tool
    """

    @staticmethod
    def get_definition() -> MCPTool:
        """Get tool definition"""
        return MCPTool(
            name="recall_memory",
            description="Recall memories from past conversations",
            input_schema={
                "type": "object",
                "properties": {
                    "user_id": {
                        "type": "string",
                        "description": "User ID"
                    },
                    "conversation_id": {
                        "type": "string",
                        "description": "Conversation ID (optional)"
                    },
                    "memory_type": {
                        "type": "string",
                        "enum": ["episodic", "semantic", "procedural", "short_term"],
                        "default": "episodic"
                    }
                },
                "required": ["user_id"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "memories": {"type": "array"},
                    "count": {"type": "integer"}
                }
            }
        )

    @staticmethod
    async def execute(
        user_id: str,
        conversation_id: Optional[str] = None,
        memory_type: str = "episodic"
    ) -> Dict[str, Any]:
        """Execute memory recall"""
        try:
            params = {
                "user_id": user_id,
                "memory_type": memory_type
            }
            if conversation_id:
                params["conversation_id"] = conversation_id

            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{settings.MEMORY_SERVICE_URL}/recall",
                    params=params
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"❌ Memory tool error: {str(e)}")
            return {"memories": [], "count": 0, "error": str(e)}
