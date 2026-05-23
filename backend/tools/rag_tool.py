import os
import glob
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.tools import tool

from core.registry import register_tool
from core.config import HF_TOKEN

# Initialize HF Token if needed
if HF_TOKEN:
    os.environ["HF_TOKEN"] = HF_TOKEN

# Dynamic directory path
DATA_DIR = os.path.join(os.path.dirname(__file__), "../data_store")
os.makedirs(DATA_DIR, exist_ok=True)

# Singleton for the retriever to load PDF only once
_retriever = None

def load_all_pdfs():
    """Scab through the entire data_store folder and load all PDFs."""
    pdf_files = glob.glob(os.path.join(DATA_DIR, "*.pdf"))
    all_docs = []
    
    # Optional fallback to original absolute path if requested or existed
    orig_path = os.path.join(os.path.dirname(__file__), "../../../../abc.pdf")
    if os.path.exists(orig_path):
        try:
            all_docs.extend(PyPDFLoader(orig_path).load())
        except Exception:
            pass
            
    for pdf in pdf_files:
        try:
            all_docs.extend(PyPDFLoader(pdf).load())
        except Exception as e:
            print(f"Failed to load {pdf}: {e}")
            
    return all_docs

def rebuild_rag_index():
    global _retriever
    _retriever = None
    return get_retriever()

def get_retriever():
    global _retriever
    if _retriever is None:
        try:
            docs = load_all_pdfs()
            
            if not docs:
                print("No PDF documents found to load.")
                return None
                
            splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
            chunks = splitter.split_documents(docs)
            
            embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
            
            vector_store = FAISS.from_documents(chunks, embeddings)
            _retriever = vector_store.as_retriever(search_type='similarity', search_kwargs={'k': 4})
        except Exception as e:
            print(f"Warning: RAG initialization failed: {e}")
            _retriever = None
            
    return _retriever

@register_tool("RAG Tool")
@tool
def rag_tool(query: str):
    """
    Retrieve relevant information from the company pdf documents or uploaded documents.
    Use this tool when the user asks factual / conceptual questions explicitly about their data.
    """
    retriever = get_retriever()
    if not retriever:
        return {"error": "RAG system not initialized. No PDFs found in the data store!"}
        
    result = retriever.invoke(query)
    context = [doc.page_content for doc in result]
    metadata = [doc.metadata for doc in result]

    return {
        'query': query,
        'context': context,
        'metadata': metadata
    }
