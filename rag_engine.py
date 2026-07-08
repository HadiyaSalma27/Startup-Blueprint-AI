"""
rag_engine.py
=============
Retrieval-Augmented Generation (RAG) engine.
Handles document loading, chunking, embedding, vector store management,
and semantic search with citation support.

Supports both FAISS and ChromaDB vector stores.
"""

import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from loguru import logger

# LangChain text splitter (moved to langchain_text_splitters in v1+)
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter  # type: ignore[no-redef]

from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    Docx2txtLoader,
    CSVLoader,
    UnstructuredMarkdownLoader,
)

# HuggingFaceEmbeddings — prefer langchain_huggingface, fall back to langchain_community
# Both require `pip install sentence-transformers`
try:
    from langchain_huggingface import HuggingFaceEmbeddings
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings  # type: ignore[no-redef]
        EMBEDDINGS_AVAILABLE = True
    except ImportError:
        EMBEDDINGS_AVAILABLE = False
        logger.warning("HuggingFaceEmbeddings not available — install: pip install sentence-transformers langchain-huggingface")

# Document schema (moved to langchain_core in v1+)
try:
    from langchain_core.documents import Document
except ImportError:
    from langchain.schema import Document  # type: ignore[no-redef]

from config import config


# ── Optional vector store imports ────────────────────────────────────────────
try:
    from langchain_community.vectorstores import FAISS
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS not available.")

try:
    from langchain_community.vectorstores import Chroma
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logger.warning("ChromaDB not available.")


class RAGEngine:
    """
    Full RAG pipeline: ingest documents → chunk → embed → store → retrieve.
    """

    def __init__(self):
        self.embedding_model: Optional[HuggingFaceEmbeddings] = None
        self.vector_store = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )
        self._index_file = os.path.join(config.VECTOR_STORE_PATH, "doc_index.json")
        self._doc_index: Dict[str, str] = {}  # filename → hash
        self._ensure_dirs()
        self._load_embedding_model()
        self._load_or_create_vector_store()

    # ── Initialisation ────────────────────────────────────────────────────────

    def _ensure_dirs(self):
        """Create storage directories if they don't exist."""
        for path in [
            config.VECTOR_STORE_PATH,
            config.KNOWLEDGE_BASE_FOLDER,
            config.UPLOAD_FOLDER,
        ]:
            os.makedirs(path, exist_ok=True)

    def _load_embedding_model(self):
        """Load the sentence-transformer embedding model."""
        if not EMBEDDINGS_AVAILABLE:
            logger.warning("sentence-transformers not installed — RAG disabled. Run: pip install sentence-transformers")
            self.embedding_model = None
            return
        try:
            logger.info(f"Loading embedding model: {config.EMBEDDING_MODEL}")
            self.embedding_model = HuggingFaceEmbeddings(
                model_name=config.EMBEDDING_MODEL,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
            logger.info("Embedding model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.embedding_model = None

    def _load_or_create_vector_store(self):
        """Load existing vector store or create a new empty one."""
        if self.embedding_model is None:
            logger.warning("Embedding model not available — vector store disabled.")
            return

        # Load document index
        if os.path.exists(self._index_file):
            try:
                with open(self._index_file, "r") as f:
                    self._doc_index = json.load(f)
            except Exception:
                self._doc_index = {}

        store_path = config.VECTOR_STORE_PATH

        try:
            if config.VECTOR_STORE_TYPE == "faiss" and FAISS_AVAILABLE:
                faiss_index = os.path.join(store_path, "index.faiss")
                if os.path.exists(faiss_index):
                    self.vector_store = FAISS.load_local(
                        store_path,
                        self.embedding_model,
                        allow_dangerous_deserialization=True,
                    )
                    logger.info("FAISS vector store loaded from disk.")
                else:
                    logger.info("No existing FAISS index found — will create on first ingest.")
            elif config.VECTOR_STORE_TYPE == "chroma" and CHROMA_AVAILABLE:
                self.vector_store = Chroma(
                    persist_directory=os.path.join(store_path, "chroma"),
                    embedding_function=self.embedding_model,
                )
                logger.info("ChromaDB vector store loaded.")
        except Exception as e:
            logger.error(f"Failed to load vector store: {e}")
            self.vector_store = None

        # Auto-ingest knowledge base documents on startup
        self._auto_ingest_knowledge_base()

    def _auto_ingest_knowledge_base(self):
        """Automatically ingest any new files in the knowledge_base folder."""
        kb_path = Path(config.KNOWLEDGE_BASE_FOLDER)
        if not kb_path.exists():
            return
        for file_path in kb_path.iterdir():
            if file_path.is_file() and file_path.suffix.lower().lstrip(".") in config.ALLOWED_EXTENSIONS:
                self.ingest_document(str(file_path))

    # ── Document Loading ──────────────────────────────────────────────────────

    def _get_loader(self, file_path: str):
        """Return the appropriate LangChain loader for the file type."""
        ext = Path(file_path).suffix.lower()
        loaders = {
            ".pdf": PyPDFLoader,
            ".txt": lambda p: TextLoader(p, encoding="utf-8"),
            ".md": UnstructuredMarkdownLoader,
            ".docx": Docx2txtLoader,
            ".doc": Docx2txtLoader,
            ".csv": CSVLoader,
        }
        loader_class = loaders.get(ext)
        if loader_class is None:
            raise ValueError(f"Unsupported file type: {ext}")
        try:
            return loader_class(file_path)
        except TypeError:
            return loader_class(file_path)

    def _file_hash(self, file_path: str) -> str:
        """Compute SHA-256 hash of a file for change detection."""
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def _save_index(self):
        """Persist the document index to disk."""
        os.makedirs(os.path.dirname(self._index_file), exist_ok=True)
        with open(self._index_file, "w") as f:
            json.dump(self._doc_index, f, indent=2)

    # ── Ingestion ─────────────────────────────────────────────────────────────

    def ingest_document(self, file_path: str) -> Dict:
        """
        Ingest a single document: load → chunk → embed → store.
        Returns status dict.
        """
        if self.embedding_model is None:
            return {"success": False, "error": "Embedding model not available"}

        filename = Path(file_path).name
        try:
            current_hash = self._file_hash(file_path)
        except Exception as e:
            return {"success": False, "error": f"Cannot read file: {e}"}

        # Skip if already indexed and unchanged
        if self._doc_index.get(filename) == current_hash:
            logger.info(f"Skipping (unchanged): {filename}")
            return {"success": True, "skipped": True, "filename": filename}

        try:
            loader = self._get_loader(file_path)
            raw_docs = loader.load()
        except Exception as e:
            logger.error(f"Failed to load {filename}: {e}")
            return {"success": False, "error": str(e)}

        # Enrich metadata
        for doc in raw_docs:
            doc.metadata["source"] = filename
            doc.metadata["file_path"] = file_path

        # Split into chunks
        chunks = self.text_splitter.split_documents(raw_docs)
        logger.info(f"Ingesting {filename}: {len(raw_docs)} pages → {len(chunks)} chunks")

        if not chunks:
            return {"success": False, "error": "No content extracted from document"}

        try:
            if self.vector_store is None:
                # Create new vector store from first batch
                if config.VECTOR_STORE_TYPE == "faiss" and FAISS_AVAILABLE:
                    self.vector_store = FAISS.from_documents(chunks, self.embedding_model)
                elif config.VECTOR_STORE_TYPE == "chroma" and CHROMA_AVAILABLE:
                    self.vector_store = Chroma.from_documents(
                        chunks,
                        self.embedding_model,
                        persist_directory=os.path.join(config.VECTOR_STORE_PATH, "chroma"),
                    )
            else:
                self.vector_store.add_documents(chunks)

            # Persist FAISS index
            if config.VECTOR_STORE_TYPE == "faiss" and FAISS_AVAILABLE:
                self.vector_store.save_local(config.VECTOR_STORE_PATH)

            # Update index
            self._doc_index[filename] = current_hash
            self._save_index()

            logger.info(f"Successfully ingested: {filename}")
            return {
                "success": True,
                "filename": filename,
                "chunks": len(chunks),
                "pages": len(raw_docs),
            }
        except Exception as e:
            logger.error(f"Failed to add to vector store: {e}")
            return {"success": False, "error": str(e)}

    def ingest_multiple(self, file_paths: List[str]) -> List[Dict]:
        """Ingest multiple documents."""
        return [self.ingest_document(fp) for fp in file_paths]

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def retrieve(self, query: str, k: Optional[int] = None) -> List[Dict]:
        """
        Retrieve top-k most relevant chunks for a query.
        Returns list of dicts with content, source, page, score.
        """
        if self.vector_store is None:
            logger.warning("Vector store not initialised — returning empty context.")
            return []

        k = k or config.TOP_K_RESULTS

        try:
            results: List[Tuple[Document, float]] = (
                self.vector_store.similarity_search_with_score(query, k=k)
            )
        except Exception as e:
            logger.error(f"Retrieval error: {e}")
            return []

        retrieved = []
        for doc, score in results:
            # Convert distance to similarity (FAISS returns L2 distance as numpy float32)
            score = float(score)
            similarity = 1 / (1 + score) if score > 0 else 1.0
            if similarity >= config.SIMILARITY_THRESHOLD:
                retrieved.append(
                    {
                        "content": doc.page_content.strip(),
                        "source": doc.metadata.get("source", "Unknown"),
                        "page": doc.metadata.get("page", "N/A"),
                        "score": round(similarity, 4),
                    }
                )

        # Sort by score descending
        retrieved.sort(key=lambda x: x["score"], reverse=True)
        return retrieved

    def format_context(self, retrieved: List[Dict]) -> str:
        """Format retrieved chunks into a clean context string with citations."""
        if not retrieved:
            return ""
        parts = []
        for i, item in enumerate(retrieved, 1):
            parts.append(
                f"[{i}] Source: {item['source']} (page {item['page']}, relevance: {item['score']:.2f})\n"
                f"{item['content']}\n"
            )
        return "\n".join(parts)

    def get_context_for_query(self, query: str) -> Tuple[str, List[Dict]]:
        """
        Convenience method: retrieve + format in one call.
        Returns (formatted_context_string, raw_results_list).
        """
        results = self.retrieve(query)
        context = self.format_context(results)
        return context, results

    # ── Knowledge Base Management ─────────────────────────────────────────────

    def list_documents(self) -> List[Dict]:
        """List all ingested documents with metadata."""
        docs = []
        kb_path = Path(config.KNOWLEDGE_BASE_FOLDER)
        upload_path = Path(config.UPLOAD_FOLDER)
        all_docs = list(kb_path.glob("*")) + list(upload_path.glob("*"))

        for file_path in all_docs:
            if file_path.is_file() and file_path.suffix.lower().lstrip(".") in config.ALLOWED_EXTENSIONS:
                indexed = file_path.name in self._doc_index
                docs.append(
                    {
                        "filename": file_path.name,
                        "size_kb": round(file_path.stat().st_size / 1024, 1),
                        "indexed": indexed,
                        "location": "knowledge_base" if file_path.parent == kb_path else "upload",
                    }
                )
        return docs

    def delete_document(self, filename: str) -> bool:
        """Remove a document from the index (re-build required for full removal)."""
        if filename in self._doc_index:
            del self._doc_index[filename]
            self._save_index()
            return True
        return False

    def get_stats(self) -> Dict:
        """Return vector store statistics."""
        total_docs = len(self._doc_index)
        store_ready = self.vector_store is not None
        return {
            "total_documents": total_docs,
            "vector_store_ready": store_ready,
            "vector_store_type": config.VECTOR_STORE_TYPE,
            "embedding_model": config.EMBEDDING_MODEL,
            "chunk_size": config.CHUNK_SIZE,
            "chunk_overlap": config.CHUNK_OVERLAP,
        }


# Module-level singleton
_rag_engine: Optional[RAGEngine] = None


def get_rag_engine() -> RAGEngine:
    """Return module-level RAG engine singleton."""
    global _rag_engine
    if _rag_engine is None:
        _rag_engine = RAGEngine()
    return _rag_engine
