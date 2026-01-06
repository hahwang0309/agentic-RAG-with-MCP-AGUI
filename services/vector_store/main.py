"""
Vector Store Service - Embeddings Management
Semantic search using ChromaDB and Sentence Transformers
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
from contextlib import asynccontextmanager
import logging
import sys
import os

# Vector store imports
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from shared.config.settings import settings
from shared.utils.helpers import chunk_text

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Global variables
chroma_client = None
embedding_model = None
collection = None


# ============================================================================
# Application Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    global chroma_client, embedding_model, collection
    
    # Startup
    try:
        # Initialize embedding model
        logger.info("📥 Loading embedding model...")
        embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("✅ Embedding model loaded")
        
        # Initialize ChromaDB
        # ✅ 최신 방식 (이렇게 바꾸세요)
        import os
        chroma_client = chromadb.PersistentClient(path=os.getenv("CHROMA_DATA_PATH", "/app/chroma_data"))
        
        # Get or create collection
        collection = chroma_client.get_or_create_collection(
            name="documents",
            metadata={"description": "Document embeddings"}
        )
        
        logger.info("✅ Vector Store Service started successfully")
        logger.info(f"📊 Collection: {collection.name}")
        logger.info(f"📈 Documents in store: {collection.count()}")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize Vector Store: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info("Vector Store Service shut down")


app = FastAPI(
    title="Vector Store Service",
    description="Embeddings Storage and Semantic Search",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================================
# Request/Response Models
# ============================================================================

class AddDocumentRequest(BaseModel):
    """문서 추가 요청"""
    id: str
    content: str
    metadata: Dict[str, Any] = {}


class SearchRequest(BaseModel):
    """검색 요청"""
    query: str
    top_k: int = 5
    filters: Dict[str, Any] = {}


# ============================================================================
# Vector Store Operations
# ============================================================================

def generate_embedding(text: str) -> List[float]:
    """Generate embedding for text"""
    try:
        embedding = embedding_model.encode(text)
        return embedding.tolist()
    except Exception as e:
        logger.error(f"❌ Error generating embedding: {str(e)}")
        raise


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    doc_count = collection.count() if collection else 0
    
    return {
        "service": "Vector Store",
        "status": "healthy",
        "collection": collection.name if collection else None,
        "document_count": doc_count,
        "embedding_model": "all-MiniLM-L6-v2",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/add")
async def add_document(request: AddDocumentRequest):
    """
    Add document to vector store
    """
    try:
        # Generate embedding
        embedding = generate_embedding(request.content)
        
        # Add to collection
        collection.add(
            ids=[request.id],
            embeddings=[embedding],
            documents=[request.content],
            metadatas=[request.metadata]
        )
        
        logger.info(f"✅ Document added: {request.id}")
        
        return {
            "success": True,
            "id": request.id,
            "embedding_dim": len(embedding)
        }
        
    except Exception as e:
        logger.error(f"❌ Error adding document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search")
async def search_documents(request: SearchRequest):
    """
    Search documents using semantic similarity
    """
    try:
        # Generate query embedding
        query_embedding = generate_embedding(request.query)
        
        # Search in collection
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=request.top_k,
            where=request.filters if request.filters else None
        )
        
        # Format results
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
        
        logger.info(f"🔍 Search complete: {len(documents)} documents found")
        
        return {
            "query": request.query,
            "documents": documents,
            "total": len(documents)
        }
        
    except Exception as e:
        logger.error(f"❌ Error searching documents: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/add_bulk")
async def add_documents_bulk(documents: List[AddDocumentRequest]):
    """
    Add multiple documents at once
    """
    try:
        ids = []
        embeddings = []
        contents = []
        metadatas = []
        
        for doc in documents:
            embedding = generate_embedding(doc.content)
            ids.append(doc.id)
            embeddings.append(embedding)
            contents.append(doc.content)
            metadatas.append(doc.metadata)
        
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=contents,
            metadatas=metadatas
        )
        
        logger.info(f"✅ Bulk add complete: {len(documents)} documents")
        
        return {
            "success": True,
            "count": len(documents)
        }
        
    except Exception as e:
        logger.error(f"❌ Error in bulk add: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete document from vector store"""
    try:
        collection.delete(ids=[document_id])
        logger.info(f"🗑️  Document deleted: {document_id}")
        
        return {"success": True, "id": document_id}
        
    except Exception as e:
        logger.error(f"❌ Error deleting document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_statistics():
    """Get vector store statistics"""
    try:
        count = collection.count()
        
        return {
            "collection": collection.name,
            "total_documents": count,
            "embedding_model": "all-MiniLM-L6-v2",
            "embedding_dimension": 384,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8005,
        log_level=settings.LOG_LEVEL.lower()
    )