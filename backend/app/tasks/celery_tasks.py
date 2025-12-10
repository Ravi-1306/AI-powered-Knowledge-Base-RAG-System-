from celery import Celery
from app.config import settings
from app.services.document_processor import DocumentProcessor
from app.services.vector_store import VectorStore
from app.models.database import SessionLocal, Document
from datetime import datetime
import os

celery_app = Celery('tasks', broker=settings.REDIS_URL, backend=settings.REDIS_URL)

@celery_app.task(bind=True)
def process_document_task(self, document_id: int, file_path: str, file_type: str):
    """Process document in background"""
    db = SessionLocal()
    doc = db.query(Document).filter(Document.id == document_id).first()
    
    try:
        # Update status
        doc.status = "processing"
        db.commit()
        
        # Extract text
        processor = DocumentProcessor()
        text = processor.extract_text(file_path, file_type)
        
        if not text or not text.strip():
            raise ValueError("No text extracted from document")
        
        # Chunk text
        chunks = processor.chunk_text(text)
        
        # Add to vector store
        vector_store = VectorStore()
        chunk_count = vector_store.add_chunks(document_id, chunks)
        
        # Update document status
        doc.status = "completed"
        doc.chunk_count = chunk_count
        doc.processed_at = datetime.utcnow()
        db.commit()
        
        # Clean up temp file
        if os.path.exists(file_path):
            os.remove(file_path)
        
        return {"status": "success", "chunks": chunk_count}
        
    except Exception as e:
        doc.status = "failed"
        doc.error_message = str(e)
        db.commit()
        
        # Clean up temp file on error
        if os.path.exists(file_path):
            os.remove(file_path)
        
        raise e
    finally:
        db.close()
