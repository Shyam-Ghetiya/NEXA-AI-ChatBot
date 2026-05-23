"""
PDF MCP Server
==============
A FastMCP server that loads PDFs from the data_store directory,
builds a FAISS vector index, and exposes semantic search tools.
"""

import os
import glob
from typing import Dict, Any
from fastmcp import FastMCP

mcp = FastMCP(name="PDF Document Server")

# Will be populated on first search call
_retriever = None
_pdf_names = []

DATA_DIR = os.environ.get("PDF_DATA_DIR", os.path.join(os.path.dirname(__file__), "../data_store"))


def _build_index():
    """Build or rebuild the FAISS index from all PDFs in data_store."""
    global _retriever, _pdf_names

    from langchain_community.document_loaders import PyPDFLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_community.vectorstores import FAISS
    from langchain_huggingface import HuggingFaceEmbeddings

    pdf_files = glob.glob(os.path.join(DATA_DIR, "*.pdf"))
    _pdf_names = [os.path.basename(p) for p in pdf_files]

    if not pdf_files:
        _retriever = None
        return

    all_docs = []
    for pdf in pdf_files:
        try:
            all_docs.extend(PyPDFLoader(pdf).load())
        except Exception as e:
            print(f"Failed to load {pdf}: {e}")

    if not all_docs:
        _retriever = None
        return

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(all_docs)

    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    vector_store = FAISS.from_documents(chunks, embeddings)
    _retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 4})


@mcp.tool
def search_pdf(query: str) -> Dict[str, Any]:
    """
    Search uploaded PDF documents for information relevant to the query.
    Use this tool when the user asks questions about their uploaded PDF documents.

    Args:
        query: The user's natural language question

    Returns:
        Dictionary with matched context or a 'not found' message
    """
    global _retriever
    if _retriever is None:
        _build_index()

    if _retriever is None:
        return {
            "found": False,
            "message": "No PDF documents have been uploaded yet. Please upload a PDF first."
        }

    results = _retriever.invoke(query)
    contexts = [doc.page_content for doc in results]
    sources = [doc.metadata.get("source", "unknown") for doc in results]

    # Check if results are meaningful (very short or empty = not found)
    combined = " ".join(contexts).strip()
    if len(combined) < 20:
        return {
            "found": False,
            "message": "The answer is not available in your PDF."
        }

    return {
        "found": True,
        "context": contexts,
        "sources": list(set(sources)),
        "message": "Found relevant information in the PDF."
    }


@mcp.tool
def get_pdf_info() -> Dict[str, Any]:
    """
    Get information about currently loaded PDF documents.

    Returns:
        Dictionary with PDF file names and count
    """
    global _pdf_names
    if not _pdf_names:
        _build_index()

    return {
        "pdf_count": len(_pdf_names),
        "pdf_files": _pdf_names,
        "data_directory": DATA_DIR
    }


if __name__ == "__main__":
    mcp.run()
