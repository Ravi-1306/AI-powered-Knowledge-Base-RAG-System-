import PyPDF2
import pdfplumber
from docx import Document as DocxDocument
from typing import List, Dict
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.config import settings

class DocumentProcessor:
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )
    
    def extract_text(self, file_path: str, file_type: str) -> str:
        """Extract text from different file types"""
        if file_type == "pdf":
            return self._extract_from_pdf(file_path)
        elif file_type in ["doc", "docx"]:
            return self._extract_from_docx(file_path)
        elif file_type == "txt":
            return self._extract_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF using pdfplumber (better than PyPDF2)"""
        text = ""
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n\n"
        except Exception as e:
            # Fallback to PyPDF2 if pdfplumber fails
            print(f"pdfplumber failed, trying PyPDF2: {e}")
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n\n"
        return text
    
    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from Word documents"""
        doc = DocxDocument(file_path)
        return "\n\n".join([paragraph.text for paragraph in doc.paragraphs if paragraph.text])
    
    def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from plain text files"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def chunk_text(self, text: str) -> List[Dict]:
        """Split text into chunks with metadata"""
        if not text or not text.strip():
            raise ValueError("Empty text provided for chunking")
            
        chunks = self.text_splitter.create_documents([text])
        return [
            {
                "content": chunk.page_content,
                "metadata": chunk.metadata,
                "index": idx
            }
            for idx, chunk in enumerate(chunks)
        ]
