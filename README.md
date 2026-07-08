# Startup Blueprint AI 🚀
### AI-Powered Startup Blueprint Generator | IBM watsonx.ai + RAG + Multi-Agent Architecture

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)](https://flask.palletsprojects.com)
[![IBM watsonx](https://img.shields.io/badge/IBM%20watsonx.ai-GPT--OSS-blue.svg)](https://ibm.com/watsonx)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Overview

**Startup Blueprint AI** is a production-ready, full-stack web application that helps entrepreneurs generate comprehensive, AI-powered startup blueprints using **IBM watsonx.ai** with **GPT-OSS Foundation Models** (Granite / Llama).

It implements a **Retrieval-Augmented Generation (RAG)** architecture backed by a FAISS vector database, and a **multi-agent orchestration** system (inspired by IBM watsonx Orchestrate) with four specialist agents coordinated by a central Coordinator Agent.

---

## Features

### 🤖 Multi-Agent Architecture
| Agent | Role |
|-------|------|
| **Coordinator Agent** | Synthesises all specialist outputs into the final blueprint |
| **Idea Validation Agent** | Evaluates problem clarity, uniqueness, and founder-market fit |
| **Market Research Agent** | Analyses TAM/SAM/SOM, trends, and competitive landscape |
| **Risk Assessment Agent** | Identifies and prioritises execution, market, and regulatory risks |
| **Funding Advisor Agent** | Recommends optimal funding strategy, specific funds, and government schemes |

### 📊 Blueprint Outputs
- Startup Summary & Executive Overview
- Problem Statement & Value Proposition
- Target Customers (detailed personas)
- **Viability Assessment** (6 scores: Innovation, Market, Execution, Funding, Regulatory, Overall)
- **Lean Canvas** (all 9 blocks)
- Business Model & Revenue Streams
- Market Analysis (TAM/SAM/SOM + trends)
- Competitor Analysis (side-by-side cards)
- Funding Recommendations (with specific funds/schemes from KB)
- Risk Assessment (severity-coded with mitigations)
- Implementation Roadmap (3 phases)
- Top 3 Priorities & Key Success Factors

### 🔍 RAG Knowledge Base
- Upload any PDF, DOCX, TXT, CSV, XLSX, MD document
- Auto-chunked (configurable size/overlap) and embedded using `sentence-transformers`
- FAISS or ChromaDB vector store
- Semantic search with citation support
- Pre-loaded knowledge base: funding guide, Startup India schemes, market research, business frameworks

### 🖥️ Frontend Features
- 💬 Conversational chat interface
- 📋 Full blueprint display page with Table of Contents
- 📊 Analytics dashboard (Chart.js radar + bar charts)
- 🗺️ Lean Canvas visualization
- ⏱️ Implementation roadmap timeline
- 💰 Funding recommendations panel
- ⚠️ Risk analysis dashboard
- 🏆 Competitor comparison cards
- 📄 Export as PDF (ReportLab)
- 📝 Export as DOCX (python-docx)
- 🕐 Blueprint history (session-based)
- 🌙 Dark mode
- 📱 Mobile responsive (Bootstrap 5)
- ⚡ Agent activity ticker (live progress visualization)

---

## Architecture

```
startup_blueprint_ai/
├── app.py                   # Flask application, all API routes
├── agents.py                # Multi-agent orchestration (IBM watsonx.ai)
├── rag_engine.py            # RAG pipeline: ingest → chunk → embed → retrieve
├── export_utils.py          # PDF (ReportLab) and DOCX (python-docx) export
├── config.py                # Environment-based configuration
├── agent_instructions.py    # ★ CUSTOMISATION HUB — all agent behaviours
├── requirements.txt
├── .env.example
│
├── templates/
│   ├── base.html            # Layout, navbar, KB modal
│   ├── index.html           # Chat interface
│   ├── blueprint.html       # Full blueprint page
│   └── dashboard.html       # Analytics dashboard
│
├── static/
│   ├── css/main.css         # Design system (light/dark)
│   └── js/
│       ├── main.js          # Dark mode, KB modal, toasts, exports
│       ├── chat.js          # Chat logic, agent ticker, message rendering
│       ├── blueprint.js     # Blueprint page: TOC, score strip
│       └── dashboard.js     # Charts, Lean Canvas, risk, funding parsers
│
├── knowledge_base/          # Pre-loaded KB documents
│   ├── funding_guide.txt
│   ├── startup_india_schemes.txt
│   ├── market_research.txt
│   └── business_frameworks.txt
│
├── uploads/                 # User-uploaded documents
├── vector_store/            # FAISS/Chroma index files
└── exports/                 # Generated PDF/DOCX files
```

---

## Quick Start

### Prerequisites
- Python 3.10+
- IBM Cloud account with watsonx.ai access
- IBM watsonx project ID

### 1. Clone and Install

```bash
git clone <your-repo>
cd startup_blueprint_ai
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
IBM_API_KEY=your_ibm_cloud_api_key
IBM_PROJECT_ID=your_watsonx_project_id
IBM_WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_MODEL_ID=ibm/granite-13b-chat-v2
FLASK_SECRET_KEY=your_random_secret_key
```

> **Without IBM credentials**: The app runs in **Demo Mode** with a pre-built sample blueprint. All UI features are fully functional.

### 3. Run

```bash
cd startup_blueprint_ai
python app.py
```

Open: http://localhost:5000

---

## IBM watsonx.ai Setup

1. Log in to [IBM Cloud](https://cloud.ibm.com)
2. Create a **watsonx.ai** service
3. Create a new **project** in watsonx.ai Studio
4. Navigate to project **Settings → Credentials** → copy Project ID
5. Generate an **IBM Cloud API key**: Manage → IAM → API Keys → Create
6. Add both to your `.env` file

### Supported Models

| Model ID | Notes |
|----------|-------|
| `ibm/granite-13b-chat-v2` | Default, best for structured output |
| `ibm/granite-20b-multilingual` | Multilingual support |
| `meta-llama/llama-3-70b-instruct` | Highest quality, slower |
| `ibm/granite-3-8b-instruct` | Fast, lightweight |

---

## Customising Agent Behaviour

All agent behaviour is controlled in `agent_instructions.py`. Edit this single file to change:

```python
# Personality
COORDINATOR_PERSONA = "You are..."
IDEA_VALIDATOR_PERSONA = "You are..."

# Blueprint generation rules
BLUEPRINT_INSTRUCTIONS = """..."""

# Scoring criteria
EVALUATION_CRITERIA = {...}

# Risk analysis depth
RISK_ANALYSIS_INSTRUCTIONS = """..."""

# Funding strategy
FUNDING_STRATEGY_INSTRUCTIONS = """..."""

# Market analysis
MARKET_ANALYSIS_INSTRUCTIONS = """..."""

# RAG retrieval behaviour
RAG_INSTRUCTIONS = """..."""

# Clarification policy
CLARIFICATION_POLICY = """..."""

# Response formatting
RESPONSE_FORMAT_INSTRUCTIONS = """..."""
```

---

## Adding Knowledge Base Documents

### Via Web UI
1. Click **Knowledge Base** button in navbar
2. Drag-and-drop or browse for files
3. Supported: PDF, TXT, DOCX, CSV, XLSX, MD, PPTX
4. Documents are auto-indexed on upload

### Via File System
Drop any supported file into the `knowledge_base/` folder.
They are automatically ingested on next app startup.

### Document Categories Recommended
- 📊 Market research reports
- 🏛️ Government scheme documents
- 💰 Funding ecosystem guides
- 📋 Startup policies and regulations
- 🏢 Industry competitor analysis
- ⚖️ Legal guidelines
- 📈 Business frameworks

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generate` | Generate startup blueprint |
| POST | `/api/chat` | Follow-up chat |
| POST | `/api/upload` | Upload KB document |
| GET  | `/api/documents` | List KB documents |
| DELETE | `/api/documents/<name>` | Delete document |
| GET  | `/api/history` | Get session history |
| POST | `/api/history/clear` | Clear history |
| GET  | `/api/blueprint/<id>` | Get blueprint by ID |
| POST | `/api/export/pdf` | Download PDF |
| POST | `/api/export/docx` | Download DOCX |
| GET  | `/api/rag/stats` | RAG engine stats |
| POST | `/api/rag/rebuild` | Rebuild vector index |
| GET  | `/api/status` | Health check |

---

## Deployment

### Deploy to Render.com

1. Push code to GitHub
2. Create new **Web Service** on [Render](https://render.com)
3. Connect your GitHub repo
4. Set **Build Command**: `pip install -r requirements.txt`
5. Set **Start Command**: `gunicorn -w 2 -b 0.0.0.0:$PORT app:app`
6. Add Environment Variables (from your `.env`)

### Deploy to IBM Cloud Code Engine

```bash
# Install IBM Cloud CLI
ibmcloud login --apikey $IBM_API_KEY

# Create project
ibmcloud ce project create --name startup-blueprint-ai

# Deploy
ibmcloud ce application create \
  --name startup-blueprint-ai \
  --image <your-container-image> \
  --env IBM_API_KEY=$IBM_API_KEY \
  --env IBM_PROJECT_ID=$IBM_PROJECT_ID \
  --port 5000
```

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t startup-blueprint-ai .
docker run -p 5000:5000 --env-file .env startup-blueprint-ai
```

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `IBM_API_KEY` | Yes* | — | IBM Cloud API key |
| `IBM_PROJECT_ID` | Yes* | — | watsonx.ai project ID |
| `IBM_WATSONX_URL` | No | us-south... | watsonx API endpoint |
| `WATSONX_MODEL_ID` | No | granite-13b-chat-v2 | LLM model |
| `FLASK_SECRET_KEY` | Yes | — | Session encryption key |
| `FLASK_DEBUG` | No | True | Debug mode |
| `VECTOR_STORE_TYPE` | No | faiss | faiss or chroma |
| `CHUNK_SIZE` | No | 512 | RAG chunk size |
| `TOP_K_RESULTS` | No | 5 | RAG results count |
| `MAX_NEW_TOKENS` | No | 4096 | LLM output length |
| `TEMPERATURE` | No | 0.7 | LLM creativity |

*App runs in Demo Mode without IBM credentials.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Flask 3.0 |
| AI/LLM | IBM watsonx.ai, ibm-watsonx-ai SDK |
| RAG | LangChain, FAISS, sentence-transformers |
| Embeddings | all-MiniLM-L6-v2 (local, no API cost) |
| PDF Export | ReportLab |
| DOCX Export | python-docx |
| Frontend | Bootstrap 5, Vanilla JS |
| Charts | Chart.js |
| Markdown | marked.js + DOMPurify |
| Deployment | Gunicorn, Render / IBM Code Engine |

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m 'Add my feature'`
4. Push: `git push origin feature/my-feature`
5. Open a Pull Request

---

*Built with ❤️ using IBM watsonx.ai*
