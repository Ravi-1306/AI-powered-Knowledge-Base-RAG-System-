from typing import Dict
from app.services.vector_store import VectorStore
from app.config import settings
import google.generativeai as genai

class RAGEngine:
    def __init__(self):
        self.vector_store = VectorStore()
        self.vector_store.rebuild_index()  # Load existing vectors
        
        # Configure based on provider
        if settings.LLM_PROVIDER == "gemini":
            if not settings.GEMINI_API_KEY:
                raise ValueError("GEMINI_API_KEY is required when using Gemini")
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
            self.use_gemini = True
        else:
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is required when using OpenAI")
            from langchain.chat_models import ChatOpenAI
            self.llm = ChatOpenAI(
                model=settings.LLM_MODEL,
                temperature=0.7,
                openai_api_key=settings.OPENAI_API_KEY
            )
            self.use_gemini = False
        
        self.system_prompt = """You are a helpful AI assistant that answers questions based on the provided context. 

Rules:
1. Only use information from the provided context
2. If the answer is not in the context, say "I don't have enough information to answer that"
3. Be concise but comprehensive
4. Cite specific parts of the context when possible
5. If context contradicts itself, mention both perspectives"""
    
    def generate_answer(self, question: str, top_k: int = 5) -> Dict:
        """Generate answer using RAG"""
        # Rebuild index if empty (to pick up new documents)
        if self.vector_store.index.ntotal == 0:
            print("Rebuilding vector index from database...")
            self.vector_store.rebuild_index()
        
        # 1. Retrieve relevant chunks
        results = self.vector_store.search(question, k=top_k)
        
        if not results:
            return {
                "answer": "I don't have any information to answer this question. Please upload relevant documents first.",
                "sources": [],
                "confidence": 0.0
            }
        
        # 2. Prepare context
        context = "\n\n---\n\n".join([chunk[0] for chunk in results])
        sources = list(set([chunk[2] for chunk in results]))
        
        # 3. Generate prompt
        prompt = f"""{self.system_prompt}

Context:
{context}

Question: {question}

Answer:"""
        
        # 4. Get LLM response
        try:
            if self.use_gemini:
                response = self.model.generate_content(prompt)
                answer = response.text
            else:
                from langchain.schema import HumanMessage
                messages = [HumanMessage(content=prompt)]
                response = self.llm(messages)
                answer = response.content
        except Exception as e:
            print(f"Error generating response: {e}")
            answer = f"Error generating response: {str(e)}"
        
        # 5. Calculate confidence (based on retrieval scores)
        avg_distance = sum([r[1] for r in results]) / len(results)
        confidence = max(0.0, 1.0 - (avg_distance / 2.0))  # Normalize
        
        return {
            "answer": answer,
            "sources": sources,
            "confidence": round(confidence, 2),
            "retrieved_chunks": len(results)
        }
