
"""
Short-term Memory Repository (Redis)
Part-9: Working memory for current session
"""
from typing import Dict, Any, Optional
import logging
from shared.config.settings import settings

logger = logging.getLogger(__name__)

class ShortTermMemory:
    """
    Short-term Memory using Redis
    Part-9: Working memory for current session
    """

    @staticmethod
    async def store_session_context(
        redis_client,
        user_id: str,
        conversation_id: str,
        context: Dict[str, Any]
    ) -> bool:
        """Store session context in Redis"""
        try:
            key = f"session:{user_id}:{conversation_id}"
            await redis_client.setex(
                key,
                settings.SHORT_TERM_MEMORY_TTL,
                str(context)
            )
            logger.info(f"💾 Short-term memory stored: {key}")
            return True
        except Exception as e:
            logger.error(f"❌ Error storing short-term memory: {str(e)}")
            return False

    @staticmethod
    async def get_session_context(
        redis_client,
        user_id: str,
        conversation_id: str
    ) -> Optional[str]:
        """Retrieve session context from Redis"""
        try:
            key = f"session:{user_id}:{conversation_id}"
            context = await redis_client.get(key)
            if context:
                logger.info(f"📖 Short-term memory retrieved: {key}")
            return context
        except Exception as e:
            logger.error(f"❌ Error retrieving short-term memory: {str(e)}")
            return None

    @staticmethod
    async def clear_session(redis_client, user_id: str, conversation_id: str) -> bool:
        """Clear session context"""
        try:
            key = f"session:{user_id}:{conversation_id}"
            await redis_client.delete(key)
            logger.info(f"🗑️  Short-term memory cleared: {key}")
            return True
        except Exception as e:
            logger.error(f"❌ Error clearing short-term memory: {str(e)}")
            return False
