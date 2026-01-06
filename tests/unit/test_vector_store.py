
import pytest
from services.vector_store.embeddings.embedding_manager import EmbeddingManager
from unittest.mock import MagicMock, patch

@pytest.fixture
def embedding_manager():
    # Mock SentenceTransformer to avoid loading model
    with patch("services.vector_store.embeddings.embedding_manager.SentenceTransformer") as mock_cls:
        mock_instance = MagicMock()
        # Mock numpy array behavior
        mock_array = MagicMock()
        mock_array.tolist.return_value = [0.1, 0.2, 0.3]
        mock_instance.encode.return_value = mock_array
        mock_cls.return_value = mock_instance
        manager = EmbeddingManager()
        return manager

@pytest.mark.parametrize("input_text, expected_type, case_desc", [
    ("test text", list, "Normal: String input"),
    ("", list, "Edge: Empty string (Model dependent, usually works)"),
])
def test_embedding_generate_cases(embedding_manager, input_text, expected_type, case_desc):
    """Test single embedding generation"""
    result = embedding_manager.generate(input_text)
    assert isinstance(result, expected_type), f"Failed case: {case_desc}"
    assert len(result) == 3 # matched mock match

def test_embedding_manager_failure(embedding_manager):
    """Edge Case: Model failure"""
    embedding_manager.model.encode.side_effect = Exception("Model Error")
    
    with pytest.raises(Exception):
        embedding_manager.generate("test")
