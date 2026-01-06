
"""
Search Documents Tool
Part-11: Standardized RAG search tool
"""
from typing import Dict, Any
import httpx
import logging
from shared.config.settings import settings
from shared.models.base import MCPTool

logger = logging.getLogger(__name__)

class SearchDocumentsTool:
    """
    MCP Tool: Search Documents
    Part-11: Standardized RAG search tool
    """

    @staticmethod
    def get_definition() -> MCPTool:
        """Get tool definition"""
        return MCPTool(
            name="search_documents",
            description="Search for relevant documents in the knowledge base using semantic search",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of documents to retrieve",
                        "default": 5
                    }
                },
                "required": ["query"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "documents": {
                        "type": "array",
                        "items": {"type": "object"}
                    },
                    "total": {"type": "integer"}
                }
            }
        )

    @staticmethod
    async def execute(query: str, top_k: int = 5) -> Dict[str, Any]:
        """Execute search"""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    f"{settings.RAG_SERVICE_URL}/search",
                    json={
                        "query": query,
                        "strategy": "single_hop",
                        "top_k": top_k
                    }
                )
                response.raise_for_status()
                result = response.json()

            return {
                "documents": result.get("documents", []),
                "total": result.get("total_retrieved", 0)
            }
        except Exception as e:
            logger.error(f"❌ Search tool error: {str(e)}")
            return {"documents": [], "total": 0, "error": str(e)}
