
import pytest
from services.mcp_server.tools.search_tool import SearchDocumentsTool

def test_search_tool_definition():
    """Test Search Tool Definition Schema"""
    definition = SearchDocumentsTool.get_definition()
    assert definition.name == "search_documents"
    assert "query" in definition.input_schema["properties"]
