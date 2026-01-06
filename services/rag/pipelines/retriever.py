
"""
Vector Store Retriever
Part-10: Document retrieval using semantic search
"""
from typing import List, Dict, Any, Optional
import httpx
import logging
from shared.config.settings import settings

logger = logging.getLogger(__name__)

class VectorRetriever:
    """
    Vector Store Retriever
    Part-10: Document retrieval using semantic search
    """

    @staticmethod
    async def retrieve(
        query: str,
        top_k: int = 5,
        filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve documents from vector store"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{settings.VECTOR_STORE_URL}/search",
                    json={
                        "query": query,
                        "top_k": top_k,
                        "filters": filters or {}
                    }
                )
                response.raise_for_status()
                result = response.json()

            documents = result.get("documents", [])
            logger.info(f"📚 Retrieved {len(documents)} documents from vector store")
            return documents

        except Exception as e:
            logger.error(f"❌ Error retrieving from vector store: {str(e)}")
            return []
