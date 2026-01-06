
"""
Config Resource
Part-11: System configuration access
"""
from typing import Dict, Any
from shared.config.settings import settings
from shared.models.base import MCPResource

class ConfigResource:
    """
    MCP Resource: Configuration
    Part-11: System configuration access
    """

    @staticmethod
    def get_definition() -> MCPResource:
        """Get resource definition"""
        return MCPResource(
            uri="config://system",
            name="System Configuration",
            description="Read-only access to system configuration",
            mime_type="application/json"
        )

    @staticmethod
    async def read() -> Dict[str, Any]:
        """Read configuration"""
        return {
            "resource": "config://system",
            "config": {
                "model": settings.DEFAULT_MODEL,
                "temperature": settings.TEMPERATURE,
                "max_tokens": settings.MAX_TOKENS,
                "top_k_retrieval": settings.TOP_K_RETRIEVAL
            }
        }
