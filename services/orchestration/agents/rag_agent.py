
"""
RAG Agent
Part-10: Specialized agent for document retrieval and question answering
"""
import logging
from typing import Dict, Any, List
from shared.config.settings import settings
from services.orchestration.tools.rag_tool import RAGTool

logger = logging.getLogger(__name__)

class RAGAgent:
    """
    RAG Agent
    Responsible for handling document retrieval and context-aware answering
    """
    def __init__(self):
        self.name = "rag_agent"
        self.rag_tool = RAGTool()

    async def execute(self, query: str, strategy: str = "single_hop") -> Dict[str, Any]:
        """
        Execute RAG operations
        """
        try:
            logger.info(f"🤖 RAG Agent: Processing query '{query}' with strategy '{strategy}'")
            
            # Execute retrieval via RAG Tool
            result = await self.rag_tool.search(
                query=query, 
                strategy=strategy
            )
            
            documents = result.get("documents", [])
            total = len(documents)
            
            logger.info(f"✅ RAG Agent: Retrieved {total} documents")
            
            return {
                "success": True,
                "documents": documents,
                "total_retrieved": total,
                "strategy_used": strategy
            }
            
        except Exception as e:
            logger.error(f"❌ RAG Agent failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "documents": []
            }
