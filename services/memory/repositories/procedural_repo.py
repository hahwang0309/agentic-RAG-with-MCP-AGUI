
"""
Procedural Memory Repository (PostgreSQL)
Part-9: Long-term storage of instructions and behavioral rules
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from services.memory.models import ProceduralMemory as ProceduralMemoryModel
import logging

logger = logging.getLogger(__name__)

class ProceduralMemoryManager:
    """
    Procedural Memory Manager
    Part-9: Long-term storage of instructions and behavioral rules
    """

    @staticmethod
    def store_instruction(
        db: Session,
        agent_name: str,
        instruction: str,
        user_id: Optional[str] = None,
        priority: int = 0
    ) -> bool:
        """Store procedural memory (instruction/rule)"""
        try:
            memory = ProceduralMemoryModel(
                user_id=user_id,
                agent_name=agent_name,
                instruction=instruction,
                priority=priority
            )
            db.add(memory)
            db.commit()

            logger.info(
                f"⚙️  Procedural memory stored: agent={agent_name}, "
                f"priority={priority}"
            )
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"❌ Error storing procedural memory: {str(e)}")
            return False

    @staticmethod
    def get_instructions(
        db: Session,
        agent_name: str,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get instructions for an agent"""
        try:
            # Get both system-wide and user-specific instructions
            query = db.query(ProceduralMemoryModel).filter(
                ProceduralMemoryModel.agent_name == agent_name,
                ProceduralMemoryModel.enabled == 1,
                or_(
                    ProceduralMemoryModel.user_id == user_id,
                    ProceduralMemoryModel.user_id.is_(None)
                )
            ).order_by(ProceduralMemoryModel.priority.desc())

            instructions = query.all()

            result = [
                {
                    "id": str(inst.id),
                    "instruction": inst.instruction,
                    "priority": inst.priority,
                    "user_specific": inst.user_id is not None,
                    "created_at": inst.created_at.isoformat()
                }
                for inst in instructions
            ]

            logger.info(
                f"📋 Procedural memory: Retrieved {len(result)} instructions "
                f"for agent {agent_name}"
            )
            return result

        except Exception as e:
            logger.error(f"❌ Error getting procedural memory: {str(e)}")
            return []
