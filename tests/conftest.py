
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock

@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    mock = MagicMock()
    # Configure async methods
    mock.get = AsyncMock(return_value=None)
    mock.setex = AsyncMock(return_value=True)
    mock.incr = AsyncMock(return_value=1)
    return mock

@pytest.fixture
def mock_db_session():
    """Mock SQLAlchemy Session"""
    mock = MagicMock()
    return mock
