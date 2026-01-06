
"""
ChromaDB Storage Handler
Part-11: Vector storage implementation
"""
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional
import logging
from shared.config.settings import settings

logger = logging.getLogger(__name__)

class ChromaStringHandler:
    """
    ChromaDB Storage Handler
    Manages embedding generation and vector storage
    """
    
    def __init__(self):
        self.chroma_client = None
        self.embedding_model = None
        self.collection = None
        
    def initialize(self):
        """Initialize ChromaDB and Embedding Model"""
        try:
            # Initialize embedding model
            logger.info("📥 Loading embedding model...")
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("✅ Embedding model loaded")

            # Initialize ChromaDB
            self.chroma_client = chromadb.Client(Settings(
                is_persistent=True,
                persist_directory="/app/chroma_data"
            ))

            # Get or create collection
            self.collection = self.chroma_client.get_or_create_collection(
                name="documents",
                metadata={"description": "Document embeddings"}
            )
            
            logger.info(f"📊 Collection: {self.collection.name}")
            logger.info(f"📈 Documents in store: {self.collection.count()}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize ChromaDB: {str(e)}")
            raise

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            embedding = self.embedding_model.encode(text)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"❌ Error generating embedding: {str(e)}")
            raise

    def add_documents(
        self, 
        ids: List[str], 
        documents: List[str], 
        metadatas: List[Dict[str, Any]]
    ) -> bool:
        """Add multiple documents"""
        try:
            embeddings = [self.generate_embedding(doc) for doc in documents]
            
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            return True
        except Exception as e:
            logger.error(f"❌ Error adding documents: {str(e)}")
            raise

    def search(
        self, 
        query: str, 
        top_k: int = 5, 
        filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Search similar documents"""
        try:
            query_embedding = self.generate_embedding(query)
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=filters
            )
            
            documents = []
            if results and results['documents']:
                for i, doc_id in enumerate(results['ids'][0]):
                    doc = {
                        "id": doc_id,
                        "content": results['documents'][0][i],
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "distance": results['distances'][0][i] if results['distances'] else None,
                        "relevance_score": 1.0 - (results['distances'][0][i] if results['distances'] else 0.0)
                    }
                    documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"❌ Error searching documents: {str(e)}")
            raise

    def delete_document(self, document_id: str) -> bool:
        """Delete document"""
        try:
            self.collection.delete(ids=[document_id])
            return True
        except Exception as e:
            logger.error(f"❌ Error deleting document: {str(e)}")
            raise

    def get_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        return {
            "collection": self.collection.name if self.collection else None,
            "count": self.collection.count() if self.collection else 0
        }

# Global instance
chroma_handler = ChromaStringHandler()
