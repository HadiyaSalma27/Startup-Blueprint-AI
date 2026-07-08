"""
app.py
======
Main Flask application entry point for Startup Blueprint AI.

Routes:
  GET  /                    — Chat interface (index page)
  GET  /blueprint           — Blueprint display page
  GET  /dashboard           — Dashboard with visualisations
  POST /api/generate        — Generate startup blueprint
  POST /api/chat            — Follow-up chat
  POST /api/upload          — Upload knowledge document
  GET  /api/documents       — List knowledge base documents
  GET  /api/history         — Conversation & blueprint history
  POST /api/export/pdf      — Export blueprint as PDF
  POST /api/export/docx     — Export blueprint as DOCX
  GET  /api/rag/stats       — RAG engine statistics
  POST /api/rag/rebuild     — Rebuild vector index
  DELETE /api/documents/<name> — Delete a document
"""

import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    send_file,
    abort,
)
from werkzeug.utils import secure_filename
from loguru import logger

from config import config
from agents import get_coordinator
from rag_engine import get_rag_engine
from export_utils import export_pdf, export_docx


# ── Flask App Setup ───────────────────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH

# Server-side filesystem sessions — avoids the 4 KB cookie size limit
# that silently drops blueprint data when session["blueprints"] grows large.
_SESSION_DIR = os.path.join(config.BASE_DIR, "flask_sessions")
os.makedirs(_SESSION_DIR, exist_ok=True)
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_FILE_DIR"] = _SESSION_DIR
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_USE_SIGNER"] = True

try:
    from flask_session import Session as FlaskSession
    FlaskSession(app)
except ImportError:
    pass  # Falls back to cookie sessions if not yet installed

# Configure logging
logger.add(
    "logs/app.log",
    rotation="10 MB",
    retention="7 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
)

os.makedirs("logs", exist_ok=True)
os.makedirs(config.EXPORTS_FOLDER, exist_ok=True)
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)


# ── Helper Functions ──────────────────────────────────────────────────────────

def _allowed_file(filename: str) -> bool:
    """Check if the uploaded file extension is allowed."""
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_EXTENSIONS
    )


def _get_session_id() -> str:
    """Get or create a unique session identifier."""
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


def _get_history() -> list:
    """Return the conversation history from the current session."""
    return session.get("conversation_history", [])


def _add_to_history(role: str, content: str):
    """Append a message to session conversation history."""
    history = _get_history()
    history.append(
        {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }
    )
    # Keep last N turns
    session["conversation_history"] = history[-config.MAX_CONVERSATION_HISTORY:]


def _get_blueprints() -> list:
    """Return all generated blueprints stored in session."""
    return session.get("blueprints", [])


def _save_blueprint(blueprint_data: dict, idea: str):
    """Save a generated blueprint to session history."""
    blueprints = _get_blueprints()
    blueprints.append(
        {
            "id": str(uuid.uuid4()),
            "idea": idea[:100],
            "timestamp": datetime.now().isoformat(),
            "scores": blueprint_data.get("scores", {}),
            "blueprint_text": blueprint_data.get("blueprint_text", ""),
            "metadata": blueprint_data.get("metadata", {}),
        }
    )
    session["blueprints"] = blueprints[-20:]  # Keep last 20
    session["current_blueprint"] = blueprints[-1]


# ── Page Routes ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Main chat interface."""
    _get_session_id()
    return render_template(
        "index.html",
        app_name=config.APP_NAME,
        app_version=config.APP_VERSION,
    )


@app.route("/blueprint")
def blueprint_page():
    """Blueprint display page."""
    current = session.get("current_blueprint", None)
    return render_template(
        "blueprint.html",
        app_name=config.APP_NAME,
        blueprint=current,
    )


@app.route("/dashboard")
def dashboard_page():
    """Dashboard with charts and analytics."""
    current = session.get("current_blueprint", None)
    return render_template(
        "dashboard.html",
        app_name=config.APP_NAME,
        blueprint=current,
    )


# ── API Routes ────────────────────────────────────────────────────────────────

@app.route("/api/generate", methods=["POST"])
def api_generate():
    """
    Generate a full startup blueprint.

    Request body (JSON):
      { "idea": "Your startup idea description..." }

    Response:
      {
        "success": true,
        "blueprint_text": "...",
        "scores": {...},
        "rag_sources": [...],
        "metadata": {...}
      }
    """
    data = request.get_json(force=True) or {}
    idea = (data.get("idea") or "").strip()

    if not idea:
        return jsonify({"success": False, "error": "Please describe your startup idea."}), 400
    if len(idea) < 5:
        return jsonify({"success": False, "error": "Please provide more detail about your idea."}), 400

    logger.info(f"Blueprint request | session={_get_session_id()} | idea={idea[:80]}")

    try:
        coordinator = get_coordinator()
        result = coordinator.generate_blueprint(
            idea=idea,
            conversation_history=_get_history(),
        )

        # Store in session
        _save_blueprint(result, idea)
        _add_to_history("user", idea)
        _add_to_history("assistant", result["blueprint_text"][:500] + "...")

        return jsonify(
            {
                "success": True,
                "blueprint_text": result["blueprint_text"],
                "scores": result["scores"],
                "rag_sources": result["rag_sources"],
                "agent_outputs": {
                    k: v[:300] + "..." for k, v in result["agent_outputs"].items()
                },
                "metadata": result["metadata"],
            }
        )
    except Exception as e:
        logger.error(f"Blueprint generation error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """
    Handle follow-up chat messages.

    Request body:
      { "message": "..." }

    Response:
      { "success": true, "response": "..." }
    """
    data = request.get_json(force=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"success": False, "error": "Empty message"}), 400

    current = session.get("current_blueprint", {})
    blueprint_text = current.get("blueprint_text", "") if current else ""

    try:
        coordinator = get_coordinator()
        response = coordinator.chat_response(
            message=message,
            conversation_history=_get_history(),
            current_blueprint=blueprint_text,
        )
        _add_to_history("user", message)
        _add_to_history("assistant", response)

        return jsonify({"success": True, "response": response})
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """
    Upload a knowledge base document.
    Accepts multipart/form-data with field 'file'.
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"success": False, "error": "Empty filename"}), 400

    if not _allowed_file(file.filename):
        return jsonify(
            {
                "success": False,
                "error": f"File type not allowed. Supported: {', '.join(config.ALLOWED_EXTENSIONS)}",
            }
        ), 400

    filename = secure_filename(file.filename)
    save_path = os.path.join(config.UPLOAD_FOLDER, filename)
    file.save(save_path)

    # Ingest into RAG
    rag = get_rag_engine()
    result = rag.ingest_document(save_path)

    if result.get("success"):
        return jsonify(
            {
                "success": True,
                "filename": filename,
                "chunks": result.get("chunks", 0),
                "message": f"'{filename}' ingested successfully ({result.get('chunks', 0)} chunks)",
            }
        )
    else:
        return jsonify({"success": False, "error": result.get("error", "Ingestion failed")}), 500


@app.route("/api/documents", methods=["GET"])
def api_documents():
    """List all knowledge base documents."""
    rag = get_rag_engine()
    docs = rag.list_documents()
    return jsonify({"success": True, "documents": docs, "total": len(docs)})


@app.route("/api/documents/<filename>", methods=["DELETE"])
def api_delete_document(filename: str):
    """Delete a document from the knowledge base."""
    rag = get_rag_engine()
    removed = rag.delete_document(filename)
    # Also remove physical file if present
    for folder in [config.UPLOAD_FOLDER, config.KNOWLEDGE_BASE_FOLDER]:
        fpath = os.path.join(folder, filename)
        if os.path.exists(fpath):
            os.remove(fpath)
    return jsonify({"success": removed, "filename": filename})


@app.route("/api/rag/stats", methods=["GET"])
def api_rag_stats():
    """Return RAG engine statistics."""
    rag = get_rag_engine()
    return jsonify({"success": True, "stats": rag.get_stats()})


@app.route("/api/rag/rebuild", methods=["POST"])
def api_rag_rebuild():
    """Rebuild the vector store from all documents."""
    global _rag_engine
    from rag_engine import _rag_engine as re_singleton
    import rag_engine
    rag_engine._rag_engine = None  # Force recreate
    rag = get_rag_engine()
    stats = rag.get_stats()
    return jsonify({"success": True, "message": "Vector store rebuilt", "stats": stats})


@app.route("/api/history", methods=["GET"])
def api_history():
    """Return conversation and blueprint history."""
    return jsonify(
        {
            "success": True,
            "conversation": _get_history(),
            "blueprints": [
                {
                    "id": b["id"],
                    "idea": b["idea"],
                    "timestamp": b["timestamp"],
                    "scores": b["scores"],
                }
                for b in _get_blueprints()
            ],
        }
    )


@app.route("/api/history/clear", methods=["POST"])
def api_clear_history():
    """Clear all conversation and blueprint history."""
    session.pop("conversation_history", None)
    session.pop("blueprints", None)
    session.pop("current_blueprint", None)
    return jsonify({"success": True, "message": "History cleared"})


@app.route("/api/blueprint/<blueprint_id>", methods=["GET"])
def api_get_blueprint(blueprint_id: str):
    """Retrieve a specific blueprint by ID."""
    blueprints = _get_blueprints()
    for b in blueprints:
        if b["id"] == blueprint_id:
            return jsonify({"success": True, "blueprint": b})
    return jsonify({"success": False, "error": "Blueprint not found"}), 404


@app.route("/api/export/pdf", methods=["POST"])
def api_export_pdf():
    """Export current blueprint as PDF."""
    data = request.get_json(force=True) or {}
    blueprint_text = data.get("blueprint_text", "")
    idea = data.get("idea", "Startup Blueprint")

    if not blueprint_text:
        current = session.get("current_blueprint", {})
        blueprint_text = current.get("blueprint_text", "") if current else ""
        idea = current.get("idea", "Startup Blueprint") if current else idea

    if not blueprint_text:
        return jsonify({"success": False, "error": "No blueprint to export"}), 400

    filepath = export_pdf(blueprint_text, idea)
    if filepath and os.path.exists(filepath):
        return send_file(
            filepath,
            as_attachment=True,
            download_name=Path(filepath).name,
            mimetype="application/pdf",
        )
    return jsonify({"success": False, "error": "PDF generation failed"}), 500


@app.route("/api/export/docx", methods=["POST"])
def api_export_docx():
    """Export current blueprint as DOCX."""
    data = request.get_json(force=True) or {}
    blueprint_text = data.get("blueprint_text", "")
    idea = data.get("idea", "Startup Blueprint")

    if not blueprint_text:
        current = session.get("current_blueprint", {})
        blueprint_text = current.get("blueprint_text", "") if current else ""
        idea = current.get("idea", "Startup Blueprint") if current else idea

    if not blueprint_text:
        return jsonify({"success": False, "error": "No blueprint to export"}), 400

    filepath = export_docx(blueprint_text, idea)
    if filepath and os.path.exists(filepath):
        return send_file(
            filepath,
            as_attachment=True,
            download_name=Path(filepath).name,
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    return jsonify({"success": False, "error": "DOCX generation failed"}), 500


@app.route("/api/status", methods=["GET"])
def api_status():
    """Health check endpoint."""
    coordinator = get_coordinator()
    rag = get_rag_engine()
    return jsonify(
        {
            "status": "ok",
            "app": config.APP_NAME,
            "version": config.APP_VERSION,
            "model": config.WATSONX_MODEL_ID,
            "demo_mode": coordinator.model is None,
            "rag_ready": rag.vector_store is not None,
            "rag_documents": len(rag._doc_index),
        }
    )


# ── Error Handlers ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(413)
def too_large(e):
    return jsonify({"error": f"File too large. Maximum: {config.MAX_CONTENT_LENGTH // (1024*1024)}MB"}), 413


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error"}), 500


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logger.info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
    logger.info(f"Model: {config.WATSONX_MODEL_ID}")
    logger.info(f"Vector Store: {config.VECTOR_STORE_TYPE}")
    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
    )
