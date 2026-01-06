
"""
Relevance Evaluator
Part-10: Evaluate if retrieved documents are relevant
"""
from typing import List, Dict, Any
import logging
from shared.config.settings import settings

logger = logging.getLogger(__name__)

class RelevanceEvaluator:
    """
    Relevance Evaluator
    Part-10: Evaluate if retrieved documents are relevant
    """

    @staticmethod
    def evaluate(
        query: str,
        documents: List[Dict[str, Any]],
        threshold: float = None
    ) -> Dict[str, Any]:
        """Evaluate document relevance"""
        threshold = threshold or settings.RELEVANCE_THRESHOLD

        if not documents:
            return {
                "is_relevant": False,
                "avg_relevance": 0.0,
                "relevant_count": 0
            }

        # Calculate average relevance
        relevance_scores = [
            doc.get("relevance_score", 0.0) for doc in documents
        ]
        avg_relevance = sum(relevance_scores) / len(relevance_scores)

        # Count relevant documents
        relevant_count = sum(1 for score in relevance_scores if score >= threshold)

        is_relevant = avg_relevance >= threshold and relevant_count > 0

        result = {
            "is_relevant": is_relevant,
            "avg_relevance": avg_relevance,
            "relevant_count": relevant_count,
            "total_count": len(documents)
        }

        logger.info(f"✅ Relevance evaluation: {result}")
        return result
