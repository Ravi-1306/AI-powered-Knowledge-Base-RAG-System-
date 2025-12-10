# AI-Powered Knowledge Base Builder (RAG System)

An intelligent document Q&A system that uses **Retrieval-Augmented Generation (RAG)** to answer questions about your uploaded documents with cited sources.

![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen) ![License](https://img.shields.io/badge/License-MIT-blue)

## 🎯 What It Does

Upload **PDF, DOCX, or TXT files** → System extracts text, creates embeddings, and stores them → Ask questions → Get **AI-powered answers with source citations**.

## ⚡ Key Features

- **Document Upload**: Drag-and-drop support for PDFs, Word docs, and text files
- **Smart Processing**: Automatic text extraction and semantic chunking
- **Vector Search**: Fast similarity search using FAISS
- **AI Responses**: Powered by Google Gemini (free API) or OpenAI
- **Source Attribution**: Every answer shows which document chunks were used
- **Confidence Scores**: See how confident the AI is in its answer
- **Async Processing**: Background workers handle document ingestion
- **Docker Ready**: Run everything in containers on your machine

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose installed
- Google Gemini API key (free) from [makersuite.google.com](https://makersuite.google.com/app/apikey)
- (Optional) OpenAI API key for GPT support

### 1. Clone & Setup

```bash
git clone https://github.com/Ravi-1306/AI-powered-Knowledge-Base-RAG-System-.git
cd AI-powered-Knowledge-Base-RAG-System-

# Copy example env file
cp backend/.env.example backend/.env

# Add your API keys to backend/.env
nano backend/.env
# Edit: GEMINI_API_KEY=your_key_here
```

### 2. Start the Application

```bash
# Start all services (PostgreSQL, Redis, Backend, Frontend, Celery)
docker-compose up -d

# Wait 30 seconds for services to initialize
sleep 30

# Check all containers are running
docker-compose ps
```

### 3. Access the App

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

## 📚 How It Works

```
1. Upload Document
   ↓
2. Extract Text (pdfplumber, python-docx)
   ↓
3. Create Chunks (recursive splitting)
   ↓
4. Generate Embeddings (sentence-transformers)
   ↓
5. Store in Database (PostgreSQL)
   ↓
6. Index Vectors (FAISS)
   ↓
7. User Asks Question
   ↓
8. Find Similar Chunks (vector search)
   ↓
9. Generate Answer (Gemini/OpenAI)
   ↓
10. Return Answer + Sources
```

## 🛠️ Technology Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | FastAPI, Python 3.10 |
| **Frontend** | React 18, TypeScript, Tailwind CSS |
| **Database** | PostgreSQL + pgvector |
| **Vector Store** | FAISS (IndexFlatL2) |
| **Embeddings** | Sentence-Transformers (all-MiniLM-L6-v2) |
| **LLM** | Google Gemini 2.0 Flash / OpenAI GPT |
| **Async Jobs** | Celery + Redis |
| **Containerization** | Docker & Docker Compose |

## 📁 Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app & routes
│   │   ├── config.py            # Settings & environment
│   │   ├── models/
│   │   │   └── database.py      # SQLAlchemy models
│   │   ├── services/
│   │   │   ├── rag_engine.py    # Core RAG logic
│   │   │   ├── vector_store.py  # FAISS wrapper
│   │   │   ├── embeddings.py    # Embedding service
│   │   │   └── document_processor.py  # Text extraction
│   │   └── tasks/
│   │       └── celery_tasks.py  # Background jobs
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example             # Copy to .env & fill in keys
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Main component
│   │   ├── components/
│   │   │   ├── ChatInterface.tsx
│   │   │   ├── FileUpload.tsx
│   │   │   └── DocumentList.tsx
│   │   └── pages/
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🔑 Environment Variables

Create `backend/.env` with:

```env
# LLM Configuration
LLM_PROVIDER=gemini           # or 'openai'
GEMINI_API_KEY=your_key_here
OPENAI_API_KEY=              # Leave empty if using Gemini

# Database
DATABASE_URL=postgresql://postgres:password@postgres:5432/ragdb

# Redis (for Celery)
REDIS_URL=redis://redis:6379/0

# Processing Settings
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
EMBEDDING_MODEL=all-MiniLM-L6-v2
GEMINI_MODEL=gemini-2.0-flash
```

⚠️ **NEVER commit `.env` file - it's in `.gitignore`**

## 💡 Usage Examples

### Upload a Document
```bash
curl -X POST \
  -F "file=@document.pdf" \
  http://localhost:8000/api/upload
```

### Ask a Question
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the main topic?",
    "session_id": "user123"
  }'
```

Response:
```json
{
  "answer": "The document discusses...",
  "sources": [1, 2],
  "confidence": 0.87,
  "session_id": "user123"
}
```

### View Processing Status
```bash
curl http://localhost:8000/api/documents
```

## 🐛 Troubleshooting

### "No chunks found" when asking questions
- Wait 30-60 seconds after upload (Celery needs time to process)
- Check `docker logs rag-celery` for processing status

### API returns 404 errors
- Ensure all containers are healthy: `docker-compose ps`
- Check backend logs: `docker logs rag-backend`

### Gemini model not found
- Update `GEMINI_MODEL` in `.env` to an available model
- Current: `gemini-2.0-flash` (check [available models](https://ai.google.dev/models))

## 📊 Performance Notes

- **First embed generation**: ~15-20 seconds (model download)
- **Document processing**: ~5-10 seconds per document
- **Query response**: ~2-3 seconds (with Gemini API)
- **Concurrent users**: Tested with 10+ simultaneous uploads

## 🔐 Security

- ✅ API keys stored in `.env` (not in Git)
- ✅ `.gitignore` prevents accidental commits
- ✅ Docker containers isolated
- ✅ No hardcoded credentials
- ✅ Database behind private network

## 📝 API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/upload` | Upload document |
| POST | `/api/chat` | Ask question |
| GET | `/api/documents` | List documents |
| GET | `/api/health` | Health check |

Full docs at http://localhost:8000/docs

## 🤝 Contributing

Found a bug? Have an improvement? Feel free to open an issue or submit a PR!

## 📄 License

MIT License - See LICENSE file for details

## 👤 Author

**Ravi Patel**
- Email: rpate7703@gmail.com
- LinkedIn: [linkedin.com/in/ravi-patel](https://linkedin.com/in/your-profile)
- GitHub: [@Ravi-1306](https://github.com/Ravi-1306)

## ⭐ Support

If this project helped you, please consider giving it a star! ⭐

---

**Last Updated**: December 2025 | **Version**: 1.0.0
