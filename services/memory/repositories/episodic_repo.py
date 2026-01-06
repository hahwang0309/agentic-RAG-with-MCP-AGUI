
"""
Episodic Memory Repository (PostgreSQL)
Part-9: Long-term storage of conversation history
"""
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from services.memory.models import Conversation, Message
import logging

logger = logging.getLogger(__name__)

class EpisodicMemory:
    """
    Episodic Memory using PostgreSQL
    Part-9: Long-term storage of conversation history
    """

    @staticmethod
    def store_messages(
        db: Session,
        user_id: str,
        conversation_id: str,
        messages: List[Dict[str, str]]
    ) -> bool:
        """Store conversation messages"""
        try:
            # Ensure conversation exists
            conv = db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).first()

            if not conv:
                conv = Conversation(
                    id=conversation_id,
                    user_id=user_id
                )
                db.add(conv)

            # Store messages
            for msg in messages:
                message = Message(
                    conversation_id=conversation_id,
                    role=msg.get("role", "user"),
                    content=msg.get("content", ""),
                    meta_info=msg.get("metadata", {})
                )
                db.add(message)

            db.commit()
            logger.info(
                f"💬 Episodic memory: Stored {len(messages)} messages "
                f"for conversation {conversation_id}"
            )
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"❌ Error storing episodic memory: {str(e)}")
            return False

    @staticmethod
    def recall_conversation(
        db: Session,
        conversation_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Recall conversation history"""
        try:
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(
                Message.timestamp.desc()
            ).limit(limit).all()

            # Reverse to get chronological order
            messages = list(reversed(messages))

            result = [
                {
                    "id": str(msg.id),
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "metadata": msg.meta_info
                }
                for msg in messages
            ]

            logger.info(
                f"🧠 Episodic memory: Recalled {len(result)} messages "
                f"from conversation {conversation_id}"
            )
            return result

        except Exception as e:
            logger.error(f"❌ Error recalling episodic memory: {str(e)}")
            return []

    @staticmethod
    def get_user_conversations(
        db: Session,
        user_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get user's recent conversations"""
        try:
            conversations = db.query(Conversation).filter(
                Conversation.user_id == user_id
            ).order_by(
                Conversation.updated_at.desc()
            ).limit(limit).all()

            result = [
                {
                    "id": str(conv.id),
                    "user_id": conv.user_id,
                    "created_at": conv.created_at.isoformat(),
                    "updated_at": conv.updated_at.isoformat(),
                    "metadata": conv.meta_info
                }
                for conv in conversations
            ]

            logger.info(f"📚 Retrieved {len(result)} conversations for user {user_id}")
            return result

        except Exception as e:
            logger.error(f"❌ Error getting conversations: {str(e)}")
            return []
