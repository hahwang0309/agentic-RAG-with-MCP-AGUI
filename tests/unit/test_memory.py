
import pytest
from services.memory.services.memory_service import MemoryService
from unittest.mock import MagicMock, patch

@pytest.fixture
def memory_service(mock_db_session):
    return MemoryService(mock_db_session)

@pytest.mark.asyncio
@pytest.mark.parametrize("user_id, conv_id, mem_type, should_succeed, expected_call, case_desc", [
    ("u1", "c1", "episodic", True, "recall_conversation", "Normal: Episodic with ID"),
    ("u1", None, "episodic", True, "get_user_conversations", "Normal: Episodic list for user"),
    ("u1", None, "semantic", True, "recall_facts", "Normal: Semantic recall"),
    ("u1", None, "procedural", True, "get_instructions", "Normal: Procedural recall"),
    ("u1", None, "invalid_type", True, None, "Edge: Invalid type (Returns empty Success=True per current impl)"), 
])
async def test_memory_recall_cases(memory_service, user_id, conv_id, mem_type, should_succeed, expected_call, case_desc):
    """
    Test Memory recall with various inputs.
    Using patch to mock static methods on repository classes.
    """
    # We strip the service logic down to verify routing logic
    # Mocking the repository classes referenced in MemoryService
    
    with patch("services.memory.services.memory_service.EpisodicMemory") as mock_episodic, \
         patch("services.memory.services.memory_service.SemanticMemoryManager") as mock_semantic, \
         patch("services.memory.services.memory_service.ProceduralMemoryManager") as mock_procedural:
        
        # Setup mocks to return list
        mock_episodic.recall_conversation.return_value = [{"id": 1}]
        mock_episodic.get_user_conversations.return_value = [{"id": 1}]
        mock_semantic.recall_facts.return_value = [{"fact": "test"}]
        mock_procedural.get_instructions.return_value = [{"step": 1}]
        
        # Execute
        result = await memory_service.recall(user_id, conv_id, mem_type)
        
        # Verify
        assert result["success"] is should_succeed, f"Failed case: {case_desc}"
        
        if expected_call == "recall_conversation":
            mock_episodic.recall_conversation.assert_called()
        elif expected_call == "get_user_conversations":
            mock_episodic.get_user_conversations.assert_called()
        elif expected_call == "recall_facts":
            mock_semantic.recall_facts.assert_called()

@pytest.mark.asyncio
async def test_memory_store_episodic_failure(memory_service):
    """Edge Case: Database failure during store"""
    with patch("services.memory.services.memory_service.EpisodicMemory") as mock_episodic:
        mock_episodic.store_messages.side_effect = Exception("DB Error")
        
        result = await memory_service.store("u1", {"conversation_id": "c1", "messages": []}, "episodic")
        
        assert result is False, "Should return False on DB error"
