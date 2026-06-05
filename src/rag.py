import logging
import os
from pathlib import Path

import chromadb
from llama_index.core import Settings, SimpleDirectoryReader, StorageContext, VectorStoreIndex
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.gemini import Gemini
from llama_index.vector_stores.chroma import ChromaVectorStore

logging.basicConfig(level=logging.INFO)


def build_or_load_index():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found. Please export it in your terminal.")

    Settings.llm = Gemini(model="models/gemini-2.5-flash", api_key=api_key)
    Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")

    db_path = str(Path.cwd() / "chroma_db")
    chroma_client = chromadb.PersistentClient(path=db_path)
    chroma_collection = chroma_client.get_or_create_collection("sec_filings_local")

    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    if chroma_collection.count() > 0:
        logging.info("Loading existing ChromaDB index...")
        index = VectorStoreIndex.from_vector_store(vector_store, storage_context=storage_context)
    else:
        logging.info("Building new index from processed text files...")
        docs_dir = Path.cwd() / "processed"
        if not docs_dir.exists():
            raise FileNotFoundError("Processed directory not found. Please run parser.py first.")

        documents = SimpleDirectoryReader(
            input_dir=str(docs_dir),
            file_metadata=lambda filename: {'file_name': Path(filename).name},
        ).load_data()

        index = VectorStoreIndex.from_documents(documents, storage_context=storage_context)
        logging.info("Index built and saved successfully!")

    return index


def query_rag(query_str: str):
    index = build_or_load_index()
    query_engine = index.as_query_engine(similarity_top_k=3)
    return query_engine.query(query_str)