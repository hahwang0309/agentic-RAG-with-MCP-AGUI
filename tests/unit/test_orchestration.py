
import pytest
from services.orchestration.agents.rag_agent import RAGAgent
from unittest.mock import AsyncMock, MagicMock

@pytest.fixture
def rag_agent():
    return RAGAgent()

@pytest.mark.asyncio
@pytest.mark.parametrize("query, strategy, mock_docs, expected_success, case_desc", [
    ("normal query", "single_hop", [{"content": "doc1"}], True, "Normal: Valid query and strategy"),
    ("complex query", "multi_hop", [{"content": "doc1"}, {"content": "doc2"}], True, "Normal: Multi-hop strategy"),
    ("", "single_hop", [], True, "Edge: Empty query (Should technically run but return empty)"), 
    ("test", "adaptive", [{"content": "doc1"}], True, "Normal: Adaptive strategy"),
])
async def test_rag_agent_execute_cases(rag_agent, query, strategy, mock_docs, expected_success, case_desc):
    """
    Test RAG Agent execution with various inputs.
    """
    # Setup Mock
    rag_agent.rag_tool.search = AsyncMock(return_value={
        "documents": mock_docs, 
        "total_retrieved": len(mock_docs)
    })
    
    # Execute
    result = await rag_agent.execute(query, strategy)
    
    # Verify
    assert result["success"] is expected_success, f"Failed case: {case_desc}"
    assert len(result["documents"]) == len(mock_docs)
    assert result["strategy_used"] == strategy

@pytest.mark.asyncio
async def test_rag_agent_tool_failure(rag_agent):
    """Edge Case: Tool failure handling"""
    rag_agent.rag_tool.search = AsyncMock(side_effect=Exception("Tool Error"))
    
    result = await rag_agent.execute("query", "single_hop")
    
    assert result["success"] is False
    assert "Tool Error" in result["error"]
