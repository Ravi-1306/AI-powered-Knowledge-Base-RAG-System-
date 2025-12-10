import faiss
import numpy as np
from typing import List, Dict, Tuple
from app.models.database import SessionLocal, Chunk
from app.services.embeddings import EmbeddingService
import pickle
import os

class VectorStore:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.dimension = self.embedding_service.dimension
        self.index = faiss.IndexFlatL2(self.dimension)
        self.chunk_ids = []
        self.index_file = "vector_index.faiss"
        self.ids_file = "chunk_ids.pkl"
    
    def add_chunks(self, document_id: int, chunks: List[Dict]):
        """Add chunks to vector store and database"""
        db = SessionLocal()
        try:
            # Generate embeddings
            texts = [chunk["content"] for chunk in chunks]
            embeddings = self.embedding_service.generate_embeddings(texts)
            
            # Add to database
            chunk_records = []
            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_record = Chunk(
                    document_id=document_id,
                    content=chunk["content"],
                    embedding=embedding,
                    chunk_index=idx,
                    metadata=str(chunk.get("metadata", {}))
                )
                db.add(chunk_record)
                chunk_records.append(chunk_record)
            
            db.commit()
            
            # Refresh to get IDs
            for rec in chunk_records:
                db.refresh(rec)
            
            # Add to FAISS index
            embeddings_array = np.array(embeddings).astype('float32')
            self.index.add(embeddings_array)
            self.chunk_ids.extend([rec.id for rec in chunk_records])
            
            # Save index
            self.save_index()
            
            return len(chunks)
        finally:
            db.close()
    
    def search(self, query: str, k: int = 5) -> List[Tuple[str, float, int]]:
        """Search for similar chunks"""
        if self.index.ntotal == 0:
            return []
            
        # Generate query embedding
        query_embedding = self.embedding_service.generate_embedding(query)
        query_vector = np.array([query_embedding]).astype('float32')
        
        # Search in FAISS
        k = min(k, self.index.ntotal)  # Don't request more than available
        distances, indices = self.index.search(query_vector, k)
        
        # Retrieve chunks from database
        db = SessionLocal()
        try:
            results = []
            for distance, idx in zip(distances[0], indices[0]):
                if idx < len(self.chunk_ids):
                    chunk_id = self.chunk_ids[idx]
                    chunk = db.query(Chunk).filter(Chunk.id == chunk_id).first()
                    if chunk:
                        results.append((chunk.content, float(distance), chunk.document_id))
            return results
        finally:
            db.close()
    
    def rebuild_index(self):
        """Rebuild FAISS index from database"""
        # Try to load from file first
        if os.path.exists(self.index_file) and os.path.exists(self.ids_file):
            try:
                self.index = faiss.read_index(self.index_file)
                with open(self.ids_file, 'rb') as f:
                    self.chunk_ids = pickle.load(f)
                print(f"Loaded index with {self.index.ntotal} vectors")
                return
            except Exception as e:
                print(f"Error loading index, rebuilding: {e}")
        
        # Rebuild from database
        db = SessionLocal()
        try:
            chunks = db.query(Chunk).all()
            if not chunks:
                print("No chunks found in database")
                return
            
            embeddings = [chunk.embedding for chunk in chunks]
            embeddings_array = np.array(embeddings).astype('float32')
            
            self.index = faiss.IndexFlatL2(self.dimension)
            self.index.add(embeddings_array)
            self.chunk_ids = [chunk.id for chunk in chunks]
            
            # Save index
            self.save_index()
            print(f"Rebuilt index with {self.index.ntotal} vectors")
        finally:
            db.close()
    
    def save_index(self):
        """Save FAISS index and chunk IDs to disk"""
        try:
            faiss.write_index(self.index, self.index_file)
            with open(self.ids_file, 'wb') as f:
                pickle.dump(self.chunk_ids, f)
        except Exception as e:
            print(f"Error saving index: {e}")
