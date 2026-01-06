
"""
Analyze Query Tool
Part-11: Query analysis tool
"""
from typing import Dict, Any
import httpx
import logging
from shared.config.settings import settings
from shared.models.base import MCPTool

logger = logging.getLogger(__name__)

class AnalyzeQueryTool:
    """
    MCP Tool: Analyze Query
    Part-11: Query analysis tool
    """

    @staticmethod
    def get_definition() -> MCPTool:
        """Get tool definition"""
        return MCPTool(
            name="analyze_query",
            description="Analyze query complexity and determine the best retrieval strategy",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The query to analyze"
                    }
                },
                "required": ["query"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "complexity": {"type": "string"},
                    "strategy": {"type": "string"},
                    "requires_multi_hop": {"type": "boolean"}
                }
            }
        )

    @staticmethod
    async def execute(query: str) -> Dict[str, Any]:
        """Execute analysis"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    f"{settings.RAG_SERVICE_URL}/analyze",
                    params={"query": query}
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"❌ Analysis tool error: {str(e)}")
            return {"error": str(e)}
