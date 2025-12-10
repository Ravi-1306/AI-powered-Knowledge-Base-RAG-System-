from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import shutil
import os
from datetime import datetime
from app.config import settings
from app.services.rag_engine import RAGEngine
from app.models.database import SessionLocal, Document, ChatHistory, init_db
from app.tasks.celery_tasks import process_document_task
import uuid

# Initialize database
init_db()

app = FastAPI(
    title="RAG Knowledge Base API",
    description="AI-Powered Knowledge Base with RAG (Retrieval-Augmented Generation)",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
try:
    rag_engine = RAGEngine()
    print(f"✅ RAG Engine initialized with {settings.LLM_PROVIDER}")
except Exception as e:
    print(f"⚠️ Warning: Could not initialize RAG engine: {e}")
    rag_engine = None

# Schemas
class ChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = "default"

class ChatResponse(BaseModel):
    answer: str
    sources: List[int]
    confidence: float
    session_id: str

class DocumentResponse(BaseModel):
    id: int
    filename: str
    status: str
    chunk_count: int
    uploaded_at: datetime
    processed_at: Optional[datetime]
    error_message: Optional[str]

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "RAG Knowledge Base API",
        "version": "1.0.0",
        "llm_provider": settings.LLM_PROVIDER,
        "docs": "/docs"
    }

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process document"""
    # Validate file
    if file.size and file.size > settings.MAX_FILE_SIZE:
        raise HTTPException(400, f"File too large. Max size: {settings.MAX_FILE_SIZE / 1024 / 1024}MB")
    
    file_ext = file.filename.split(".")[-1].lower()
    if file_ext not in ["pdf", "docx", "txt", "doc"]:
        raise HTTPException(400, f"Unsupported file type: {file_ext}. Supported: pdf, docx, txt")
    
    # Create temp directory if it doesn't exist
    temp_dir = "temp_uploads"
    os.makedirs(temp_dir, exist_ok=True)
    
    # Save file temporarily with unique name
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    temp_path = os.path.join(temp_dir, unique_filename)
    
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(500, f"Error saving file: {str(e)}")
    
    # Create database record
    db = SessionLocal()
    try:
        doc = Document(
            filename=file.filename,
            file_type=file_ext,
            status="processing"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        doc_id = doc.id
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Database error: {str(e)}")
    finally:
        db.close()
    
    # Process asynchronously
    try:
        process_document_task.delay(doc_id, temp_path, file_ext)
    except Exception as e:
        # If Celery is not running, process synchronously
        print(f"⚠️ Celery not available, processing synchronously: {e}")
        try:
            from app.tasks.celery_tasks import process_document_task as process_func
            # Call the function directly without Celery
            from app.services.document_processor import DocumentProcessor
            from app.services.vector_store import VectorStore
            
            db = SessionLocal()
            doc = db.query(Document).filter(Document.id == doc_id).first()
            try:
                processor = DocumentProcessor()
                text = processor.extract_text(temp_path, file_ext)
                chunks = processor.chunk_text(text)
                vector_store = VectorStore()
                chunk_count = vector_store.add_chunks(doc_id, chunks)
                doc.status = "completed"
                doc.chunk_count = chunk_count
                doc.processed_at = datetime.utcnow()
                db.commit()
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception as proc_error:
                doc.status = "failed"
                doc.error_message = str(proc_error)
                db.commit()
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            finally:
                db.close()
        except Exception as sync_error:
            print(f"Error in synchronous processing: {sync_error}")
    
    return {
        "document_id": doc_id,
        "filename": file.filename,
        "status": "processing",
        "message": "Document uploaded successfully. Processing in background."
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with the knowledge base"""
    if not rag_engine:
        raise HTTPException(503, "RAG engine not initialized. Please check API keys in .env file.")
    
    if not request.question or not request.question.strip():
        raise HTTPException(400, "Question cannot be empty")
    
    try:
        result = rag_engine.generate_answer(request.question)
        
        # Save to chat history
        db = SessionLocal()
        try:
            chat_record = ChatHistory(
                session_id=request.session_id,
                question=request.question,
                answer=result["answer"],
                sources=[str(s) for s in result["sources"]]
            )
            db.add(chat_record)
            db.commit()
        except Exception as e:
            print(f"Error saving chat history: {e}")
        finally:
            db.close()
        
        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            confidence=result["confidence"],
            session_id=request.session_id
        )
    except Exception as e:
        raise HTTPException(500, f"Error generating answer: {str(e)}")

@app.get("/api/documents", response_model=List[DocumentResponse])
async def list_documents():
    """List all documents"""
    db = SessionLocal()
    try:
        docs = db.query(Document).order_by(Document.uploaded_at.desc()).all()
        return [
            DocumentResponse(
                id=doc.id,
                filename=doc.filename,
                status=doc.status,
                chunk_count=doc.chunk_count,
                uploaded_at=doc.uploaded_at,
                processed_at=doc.processed_at,
                error_message=doc.error_message
            )
            for doc in docs
        ]
    finally:
        db.close()

@app.get("/api/documents/{document_id}")
async def get_document(document_id: int):
    """Get document details"""
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise HTTPException(404, "Document not found")
        return DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            status=doc.status,
            chunk_count=doc.chunk_count,
            uploaded_at=doc.uploaded_at,
            processed_at=doc.processed_at,
            error_message=doc.error_message
        )
    finally:
        db.close()

@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: int):
    """Delete a document"""
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise HTTPException(404, "Document not found")
        
        # TODO: Also delete chunks and rebuild vector index
        db.delete(doc)
        db.commit()
        return {"message": "Document deleted successfully"}
    finally:
        db.close()

@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session"""
    db = SessionLocal()
    try:
        history = db.query(ChatHistory).filter(
            ChatHistory.session_id == session_id
        ).order_by(ChatHistory.created_at.asc()).all()
        
        return [
            {
                "question": chat.question,
                "answer": chat.answer,
                "sources": chat.sources,
                "created_at": chat.created_at
            }
            for chat in history
        ]
    finally:
        db.close()

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    from sqlalchemy import text
    db = SessionLocal()
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    finally:
        db.close()
    
    return {
        "status": "healthy",
        "llm_provider": settings.LLM_PROVIDER,
        "database": db_status,
        "rag_engine": "initialized" if rag_engine else "not initialized"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
