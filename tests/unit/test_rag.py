
import pytest
from services.rag.pipelines.generator import Generator
from unittest.mock import AsyncMock, MagicMock

@pytest.fixture
def generator():
    gen = Generator()
    # Mock LLM
    gen.llm = AsyncMock()
    # output wrapper for ainvoke
    mock_response = MagicMock()
    mock_response.content = "Mock Answer"
    gen.llm.ainvoke.return_value = mock_response
    return gen

@pytest.mark.asyncio
@pytest.mark.parametrize("context, query, expected_content, case_desc", [
    ("valid context", "valid query", "Mock Answer", "Normal: Valid inputs"),
    ("", "valid query", "Mock Answer", "Edge: Empty context (LLM might hallucinate but code runs)"),
    ("valid context", "", "Mock Answer", "Edge: Empty query"),
])
async def test_generator_execute_cases(generator, context, query, expected_content, case_desc):
    """Test Generator with various inputs"""
    
    result = await generator.generate(context, query)
    
    assert result == expected_content, f"Failed case: {case_desc}"
    
    # Verify prompt construction handled empty strings gracefully (no crash)
    generator.llm.ainvoke.assert_called_once()

@pytest.mark.asyncio
async def test_generator_llm_failure(generator):
    """Edge Case: LLM API Failure"""
    generator.llm.ainvoke.side_effect = Exception("API Error")
    
    result = await generator.generate("ctx", "q")
    
    assert "I apologize" in result, "Should return polite error message on failure"
