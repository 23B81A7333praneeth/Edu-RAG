import os
import shutil
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain

CHROMA_PATH = "chroma_db"

def get_vector_store():
    # Use HuggingFace embeddings locally since Grok doesn't provide an embedding model
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)

def get_llm():
    api_key = os.getenv("XAI_API_KEY", os.getenv("GROK_API_KEY", ""))
    
    # If the user provided a Groq API key (starts with gsk_), route to Groq
    if api_key.startswith("gsk_"):
        return ChatOpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
            model="llama-3.3-70b-versatile",
            temperature=0
        )
    
    # Otherwise assume it's a real xAI key
    return ChatOpenAI(
        api_key=api_key,
        base_url="https://api.x.ai/v1",
        model="grok-beta",
        temperature=0
    )

def process_pdf(file_path):
    # 1. Document Ingestion
    loader = PyMuPDFLoader(file_path)
    documents = loader.load()
    
    # Clean text extracted from PyMuPDF
    for doc in documents:
        doc.page_content = " ".join(doc.page_content.split())

    # 2. Smart Chunking
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, 
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )
    chunks = text_splitter.split_documents(documents)

    # 3. Embeddings & Storage
    if not chunks:
        return False
        
    db = get_vector_store()
    db.add_documents(chunks)
    
    return True

def clear_database():
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)
        return True
    return False

def rewrite_query(query: str):
    """
    Rewrites poorly formed user queries into better queries for semantic search.
    """
    llm = get_llm()
    rewrite_prompt = PromptTemplate(
        input_variables=["query"],
        template="Rewrite the following user query to be a well-structured, clear question suitable for information retrieval. Only output the rewritten question.\n\nOriginal Query: {query}\nRewritten Question:"
    )
    chain = rewrite_prompt | llm
    result = chain.invoke({"query": query})
    return result.content

def query_rag(query: str):
    # Process poorly formed queries
    smart_query = rewrite_query(query)
    
    db = get_vector_store()
    
    # Custom QA Prompt
    system_prompt = (
        "You are an intelligent educational assistant. Use the following pieces of retrieved context to answer the user's question. "
        "If you do not know the answer based ONLY on the provided context, gracefully state 'I don’t know'. "
        "Do not hallucinate or make up information. "
        "\n\nContext: {context}"
    )
    
    prompt = PromptTemplate(
        input_variables=["context", "input"],
        template=system_prompt + "\n\nQuestion: {input}\nAnswer:"
    )
    
    llm = get_llm()
    
    question_answer_chain = create_stuff_documents_chain(llm, prompt)
    retriever = db.as_retriever(search_type="similarity", search_kwargs={"k": 4})
    rag_chain = create_retrieval_chain(retriever, question_answer_chain)
    
    response = rag_chain.invoke({"input": smart_query})
    
    # Manual similarity search to obtain relevance scores
    docs_with_scores = db.similarity_search_with_relevance_scores(smart_query, k=4)
    
    sources = []
    seen = set()
    for doc, score in docs_with_scores:
        source_name = doc.metadata.get("source", "Unknown Document")
        page = doc.metadata.get("page", "?")
        label = f"{os.path.basename(source_name)} (Page {page})"
        if label not in seen:
            sources.append({"name": label, "score": score})
            seen.add(label)
            
    return response["answer"], sources, smart_query
