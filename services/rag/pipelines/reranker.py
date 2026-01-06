
"""
Document Reranker
Part-10: Rerank documents based on relevance
"""
from typing import List, Dict, Any
import logging
from shared.utils.helpers import calculate_relevance_score

logger = logging.getLogger(__name__)

class DocumentReranker:
    """
    Document Reranker
    Part-10: Rerank documents based on relevance
    """

    @staticmethod
    def rerank(
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Rerank documents using relevance scoring
        In production, use cross-encoder models
        """
        if not documents:
            return []

        # Calculate relevance scores
        for doc in documents:
            content = doc.get("content", "")
            relevance = calculate_relevance_score(query, content)
            doc["rerank_score"] = relevance

        # Sort by rerank score
        reranked = sorted(
            documents,
            key=lambda x: x.get("rerank_score", 0.0),
            reverse=True
        )

        # Return top-k
        result = reranked[:top_k]
        logger.info(f"🎯 Reranked to top {len(result)} documents")
        return result
