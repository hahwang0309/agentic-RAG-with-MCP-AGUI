
"""
Query Complexity Analyzer
Part-10: Adaptive RAG - Determines retrieval strategy
"""
from typing import Dict, Any
import logging
from shared.models.base import QueryComplexity, RetrievalStrategy

logger = logging.getLogger(__name__)

class QueryAnalyzer:
    """
    Query Complexity Analyzer
    Part-10: Adaptive RAG - Determines retrieval strategy
    """

    @staticmethod
    def analyze(query: str) -> Dict[str, Any]:
        """Analyze query and determine strategy"""
        word_count = len(query.split())

        # Detect comparison questions
        comparison_keywords = ['compare', 'versus', 'vs', 'difference', 'better', 'worse']
        has_comparison = any(kw in query.lower() for kw in comparison_keywords)

        # Detect complex reasoning
        complex_keywords = ['why', 'how', 'explain', 'analyze', 'evaluate']
        has_complex_reasoning = any(kw in query.lower() for kw in complex_keywords)

        # Detect multiple questions
        has_multiple_questions = query.count('?') > 1

        # Determine complexity and strategy
        if word_count < 10 and not has_comparison and not has_complex_reasoning:
            complexity = QueryComplexity.SIMPLE
            strategy = RetrievalStrategy.SINGLE_HOP
        elif has_multiple_questions or has_comparison:
            complexity = QueryComplexity.COMPLEX
            strategy = RetrievalStrategy.MULTI_HOP
        else:
            complexity = QueryComplexity.MODERATE
            strategy = RetrievalStrategy.SINGLE_HOP

        result = {
            "complexity": complexity.value,
            "strategy": strategy.value,
            "word_count": word_count,
            "has_comparison": has_comparison,
            "has_complex_reasoning": has_complex_reasoning,
            "requires_multi_hop": has_multiple_questions or has_comparison
        }

        logger.info(f"📊 Query Analysis: {result}")
        return result
