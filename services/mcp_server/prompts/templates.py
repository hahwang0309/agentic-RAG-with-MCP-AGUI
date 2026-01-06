
"""
MCP Prompts Templates
Standard prompts for MCP tools
"""

TEMPLATES = {
    "summarize_doc": """
    Please summarize the following document:
    
    {content}
    
    Summary:
    """,
    
    "extract_keywords": """
    Extract key topics and entities from the text below:
    
    {content}
    
    Keywords:
    """,
    
    "analyze_query": """
    Analyze the complexity of this query and suggest a retrieval strategy:
    
    Query: {query}
    
    Output JSON format: {"complexity": "...", "strategy": "..."}
    """
}
