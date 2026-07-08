"""
config.py — Centralised application configuration loaded from .env
All credentials and tuneable settings live here.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # ── Flask ────────────────────────────────────────────────────────────────
    SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "dev-secret-key-change-me")
    DEBUG: bool = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    HOST: str = os.getenv("FLASK_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("FLASK_PORT", 5000))
    ENV: str = os.getenv("FLASK_ENV", "development")

    # ── IBM watsonx.ai ───────────────────────────────────────────────────────
    IBM_API_KEY: str = os.getenv("IBM_API_KEY", "")
    IBM_PROJECT_ID: str = os.getenv("IBM_PROJECT_ID", "")
    IBM_WATSONX_URL: str = os.getenv(
        "IBM_WATSONX_URL", "https://us-south.ml.cloud.ibm.com"
    )
    WATSONX_MODEL_ID: str = os.getenv(
        "WATSONX_MODEL_ID", "ibm/granite-13b-chat-v2"
    )

    # ── Generation Parameters ────────────────────────────────────────────────
    MAX_NEW_TOKENS: int = int(os.getenv("MAX_NEW_TOKENS", 4096))
    MIN_NEW_TOKENS: int = int(os.getenv("MIN_NEW_TOKENS", 50))
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", 0.7))
    TOP_P: float = float(os.getenv("TOP_P", 0.9))
    TOP_K: int = int(os.getenv("TOP_K", 50))
    REPETITION_PENALTY: float = float(os.getenv("REPETITION_PENALTY", 1.1))

    # ── RAG / Vector Store ───────────────────────────────────────────────────
    VECTOR_STORE_TYPE: str = os.getenv("VECTOR_STORE_TYPE", "faiss")
    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", 512))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", 50))
    TOP_K_RESULTS: int = int(os.getenv("TOP_K_RESULTS", 5))
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", 0.3))

    # ── File Storage ─────────────────────────────────────────────────────────
    BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
    UPLOAD_FOLDER: str = os.path.join(BASE_DIR, os.getenv("UPLOAD_FOLDER", "uploads"))
    KNOWLEDGE_BASE_FOLDER: str = os.path.join(
        BASE_DIR, os.getenv("KNOWLEDGE_BASE_FOLDER", "knowledge_base")
    )
    VECTOR_STORE_PATH: str = os.path.join(
        BASE_DIR, os.getenv("VECTOR_STORE_PATH", "vector_store")
    )
    EXPORTS_FOLDER: str = os.path.join(
        BASE_DIR, os.getenv("EXPORTS_FOLDER", "exports")
    )
    MAX_CONTENT_LENGTH: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", 50)) * 1024 * 1024
    ALLOWED_EXTENSIONS: set = {
        "pdf", "txt", "docx", "doc", "csv", "xlsx", "md", "pptx"
    }

    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = os.getenv("APP_NAME", "Startup Blueprint AI")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    MAX_CONVERSATION_HISTORY: int = int(os.getenv("MAX_CONVERSATION_HISTORY", 20))
    SESSION_TIMEOUT_MINUTES: int = int(os.getenv("SESSION_TIMEOUT_MINUTES", 60))


config = Config()
