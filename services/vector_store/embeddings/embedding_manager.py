
"""
Embedding Manager
Handles generation of embeddings for Vector Store
"""
import logging
from typing import List
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

class EmbeddingManager:
    """
    Embedding Manager using SentenceTransformers
    """
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        logger.info(f"✅ Embedding model loaded: {model_name}")

    def generate(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        """
        try:
            embedding = self.model.encode(text)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"❌ Error generating embedding: {str(e)}")
            raise

    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a batch of texts
        """
        try:
            embeddings = self.model.encode(texts)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"❌ Error generating batch embeddings: {str(e)}")
            raise
