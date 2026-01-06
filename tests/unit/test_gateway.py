
import pytest
from services.gateway.middleware.rate_limit import check_rate_limit
from unittest.mock import AsyncMock

@pytest.mark.asyncio
@pytest.mark.parametrize("current_value, limit, expected_result, case_description", [
    (b"5", 10, True, "Normal: Well below limit"),
    (b"9", 10, True, "Boundary: Just below limit (9 < 10)"),
    (b"10", 10, False, "Boundary: At limit (10 == 10)"),
    (b"11", 10, False, "Edge: Above limit"),
    (None, 10, True, "Edge: First request (No Redis key)"),
])
async def test_check_rate_limit_cases(mock_redis, current_value, limit, expected_result, case_description):
    """
    Test check_rate_limit with various input scenarios.
    
    Args:
        current_value: Value returned by Redis get()
        limit: Rate limit threshold
        expected_result: Expected boolean return value
        case_description: Description of the test case
    """
    # Setup Mock
    mock_redis.get.return_value = current_value
    
    # Execute
    result = await check_rate_limit(mock_redis, "user123", limit=limit, window=60)
    
    # Verify
    assert result is expected_result, f"Failed case: {case_description}"

@pytest.mark.asyncio
async def test_rate_limit_redis_failure(mock_redis):
    """Edge Case: Redis failure should be fail-open (Allow request)"""
    mock_redis.get.side_effect = Exception("Redis connection failed")
    
    result = await check_rate_limit(mock_redis, "user123", limit=10, window=60)
    
    assert result is True, "Should fail-open to True on Redis error"
