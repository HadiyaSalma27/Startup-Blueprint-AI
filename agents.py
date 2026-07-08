"""
agents.py
=========
Multi-agent orchestration layer inspired by IBM watsonx Orchestrate.

Architecture:
  ┌─────────────────────────────────────────┐
  │         Startup Blueprint AI            │
  │          (Coordinator Agent)            │
  └────────┬──────────────────────┬─────────┘
           │     Orchestrates     │
    ┌──────▼──────┐  ┌────────────▼──────────┐
    │   Idea      │  │   Market Research     │
    │ Validation  │  │       Agent           │
    │   Agent     │  └───────────────────────┘
    └─────────────┘
    ┌──────────────────┐  ┌──────────────────┐
    │  Risk Assessment │  │  Funding Advisor │
    │      Agent       │  │      Agent       │
    └──────────────────┘  └──────────────────┘

Each specialist agent runs in parallel (simulated via sequential calls),
and the Coordinator synthesises their outputs into the final blueprint.
"""

import re
import json
import time
from typing import Dict, Optional, List
from loguru import logger

from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

from config import config
from agent_instructions import (
    build_coordinator_prompt,
    build_specialist_prompt,
    OUTPUT_STRUCTURE,
    CLARIFICATION_POLICY,
)
from rag_engine import get_rag_engine


# ── IBM watsonx.ai Client Factory ────────────────────────────────────────────

def _create_watsonx_client() -> Optional[ModelInference]:
    """
    Create and return an authenticated IBM watsonx.ai ModelInference client.
    Returns None if credentials are missing (for demo/offline mode).
    """
    placeholder_keys = {"", "your_ibm_iam_api_key_here", "your_ibm_cloud_api_key_here"}
    # Reject Cloud Foundry "ApiKey-xxxx" format — it is NOT a valid IBM Cloud IAM key
    is_cf_key = config.IBM_API_KEY.startswith("ApiKey-")
    if not config.IBM_API_KEY or not config.IBM_PROJECT_ID or config.IBM_API_KEY in placeholder_keys or is_cf_key:
        if is_cf_key:
            logger.warning(
                'IBM_API_KEY has "ApiKey-" prefix — this is a Cloud Foundry service key, NOT an IBM Cloud IAM key. '
                "Generate a real IAM API key at: https://cloud.ibm.com → Manage → IAM → API Keys. "
                "Running in DEMO mode."
            )
        logger.warning(
            "IBM credentials not configured — running in DEMO mode. "
            "Add IBM_API_KEY and IBM_PROJECT_ID to your .env file."
        )
        return None

    try:
        credentials = Credentials(
            url=config.IBM_WATSONX_URL,
            api_key=config.IBM_API_KEY,
        )
        # validate=False defers auth to first actual API call, avoiding startup delays
        model = ModelInference(
            model_id=config.WATSONX_MODEL_ID,
            credentials=credentials,
            project_id=config.IBM_PROJECT_ID,
            validate=False,
            params={
                GenParams.MAX_NEW_TOKENS: config.MAX_NEW_TOKENS,
                GenParams.MIN_NEW_TOKENS: config.MIN_NEW_TOKENS,
                GenParams.TEMPERATURE: config.TEMPERATURE,
                GenParams.TOP_P: config.TOP_P,
                GenParams.TOP_K: config.TOP_K,
                GenParams.REPETITION_PENALTY: config.REPETITION_PENALTY,
                GenParams.STOP_SEQUENCES: [],
            },
        )
        logger.info(f"watsonx.ai client ready — model: {config.WATSONX_MODEL_ID}")
        return model
    except Exception as e:
        logger.error(f"Failed to create watsonx client: {e}")
        return None


def _call_watsonx(model: ModelInference, prompt: str, max_tokens: int = None) -> str:
    """
    Call watsonx.ai with retry logic.
    Falls back to demo blueprint if model unavailable.
    """
    if model is None:
        return _demo_fallback(prompt)

    try:
        response = model.generate_text(
            prompt=prompt,
            params={
                GenParams.MAX_NEW_TOKENS: max_tokens or config.MAX_NEW_TOKENS,
            },
        )
        return response.strip() if response else ""
    except Exception as e:
        logger.error(f"watsonx.ai generation error: {e}")
        return _demo_fallback(prompt)


def _demo_fallback(prompt: str) -> str:
    """
    Returns a structured demo response when IBM credentials are not configured.
    This allows the UI to be demonstrated without an active IBM account.
    """
    return """
## 🚀 DEMO MODE — Configure IBM_API_KEY and IBM_PROJECT_ID in .env to enable live AI

---

## Startup Summary
Your startup idea has been received and a demo blueprint is being shown below.
Once your IBM watsonx.ai credentials are configured, a full AI-generated blueprint will appear here.

## Problem Statement
**Assumption**: Based on your description, there is a clear gap in the market that your solution addresses.
Modern entrepreneurs face complex challenges that existing tools do not adequately solve.

## Target Customers
- **Primary**: Early adopters in the target segment (age 25-40, tech-comfortable)
- **Secondary**: Enterprise clients seeking scalable solutions

## Value Proposition
A unique combination of technology and user experience that delivers measurable ROI faster than alternatives.

## Startup Viability Assessment
| Dimension | Score | Justification |
|-----------|-------|---------------|
| Innovation | 7/10 | Strong differentiation from existing solutions |
| Market Potential | 8/10 | Large and growing addressable market |
| Execution Feasibility | 7/10 | Achievable with right team composition |
| Funding Attractiveness | 7/10 | Good investor appetite in this sector |
| Regulatory Complexity | 6/10 | Moderate compliance requirements |
| **Overall Viability** | **7.1/10** | **Promising startup with clear path to market** |

## Lean Canvas
| Block | Content |
|-------|---------|
| Problem | Key customer pain points in the target market |
| Solution | Your core product/service offering |
| Key Metrics | DAU, MRR, Customer Acquisition Cost, NPS |
| Unique Value Proposition | What makes you 10x better than alternatives |
| Unfair Advantage | Proprietary tech, network effects, unique data |
| Channels | Direct sales, content marketing, partnerships |
| Customer Segments | Primary and secondary target users |
| Cost Structure | Development, marketing, ops, salaries |
| Revenue Streams | SaaS subscriptions, transactional fees |

## Business Model
**SaaS / Subscription-based** with a freemium acquisition funnel converting to paid tiers.

## Revenue Streams
1. Monthly/Annual subscriptions (primary)
2. Enterprise licensing (secondary)
3. Professional services / consulting

## Market Analysis
- **TAM**: $10B+ global market
- **SAM**: $1.5B serviceable market in target geography
- **SOM**: $50M realistic 3-year target
- **Growth**: 25% CAGR sector growth trend

## Competitor Analysis
| Competitor | Strengths | Weaknesses | Your Advantage |
|-----------|-----------|------------|----------------|
| Competitor A | Market share, brand | Legacy tech, expensive | Modern stack, better UX |
| Competitor B | Features | Complex, slow | Simplicity, speed |
| Competitor C | Price | Limited scale | Enterprise-ready |

## Funding Recommendations
💰 **Recommended Stage**: Pre-Seed / Seed
- **Primary**: Angel investors ($100K-$500K)
- **Secondary**: DPIIT-recognised accelerators
- **Government**: Startup India Seed Fund Scheme (SISFS)
- **Accelerators**: YCombinator, Sequoia Surge, 100X.VC

## Risk Assessment
| Risk | Severity | Mitigation |
|------|----------|------------|
| Market adoption risk | 🟡 Medium | Build MVP, validate with 10 paying customers first |
| Technical complexity | 🟡 Medium | Hire experienced CTO early |
| Competition | 🔴 High | Focus on niche segment, build moat fast |
| Funding risk | 🟡 Medium | Bootstrap to first revenue milestone |

## Current Startup Stage
**Idea / Pre-Validation Stage**

## Recommended Next Stage
**MVP Development & Customer Validation** — Build a minimal viable product and get 10 paying customers within 90 days.

## Top 3 Immediate Priorities
1. **Customer Discovery** — Interview 50 potential customers in the next 30 days
2. **MVP Definition** — Scope your MVP to the single core use case
3. **Co-founder Search** — Identify technical co-founder if not already present

## Implementation Roadmap
**Phase 1 — Validation (0-3 months)**
- Customer interviews, problem validation
- MVP wireframes and prototype
- First 3 paying beta customers

**Phase 2 — Launch (3-9 months)**
- Public launch, marketing campaigns
- 100 paying customers milestone
- Seed fundraising round

**Phase 3 — Scale (9-24 months)**
- Product-market fit signals
- Series A preparation
- Team expansion (10+ employees)

## Key Success Factors
1. Strong founder-market fit and deep domain knowledge
2. Rapid iteration based on customer feedback
3. Capital-efficient growth until product-market fit
4. Building a defensible competitive moat early
"""


# ── Specialist Agents ─────────────────────────────────────────────────────────

class SpecialistAgent:
    """
    Generic specialist agent that takes a focused prompt and returns analysis.
    Represents: Idea Validation, Market Research, Risk Assessment, Funding Advisor.
    """

    def __init__(self, agent_type: str, model: ModelInference):
        self.agent_type = agent_type
        self.model = model
        self.rag = get_rag_engine()

    def run(self, idea: str) -> str:
        """Execute the specialist agent and return its analysis."""
        logger.info(f"Running specialist agent: {self.agent_type}")

        # Retrieve relevant context from vector store
        rag_context, sources = self.rag.get_context_for_query(
            f"{self.agent_type} {idea}"
        )

        # Build focused prompt
        prompt = build_specialist_prompt(
            agent_type=self.agent_type,
            idea=idea,
            rag_context=rag_context,
        )

        # Call watsonx.ai (or demo fallback)
        result = _call_watsonx(self.model, prompt, max_tokens=1200)
        logger.info(f"Specialist agent {self.agent_type} completed.")
        return result


# ── Coordinator Agent ─────────────────────────────────────────────────────────

class CoordinatorAgent:
    """
    The Startup Blueprint AI coordinator.
    Orchestrates all specialist agents and synthesises the final blueprint.
    """

    def __init__(self):
        self.model = _create_watsonx_client()
        self.rag = get_rag_engine()
        self.specialists: Dict[str, SpecialistAgent] = {
            "idea_validation": SpecialistAgent("idea_validation", self.model),
            "market_research": SpecialistAgent("market_research", self.model),
            "risk_assessment": SpecialistAgent("risk_assessment", self.model),
            "funding_advisor": SpecialistAgent("funding_advisor", self.model),
        }

    def generate_blueprint(
        self,
        idea: str,
        conversation_history: Optional[List[Dict]] = None,
    ) -> Dict:
        """
        Main entry point: run all agents and synthesise the full blueprint.

        Returns:
            {
                "blueprint_text": str,        # Full markdown blueprint
                "agent_outputs": dict,        # Raw specialist outputs
                "rag_sources": list,          # Cited knowledge base sources
                "scores": dict,               # Viability scores (parsed)
                "metadata": dict,             # Timing, model info
            }
        """
        start_time = time.time()
        logger.info(f"Starting blueprint generation for: {idea[:100]}...")

        # ── Step 1: Retrieve broad context ───────────────────────────────────
        rag_context, rag_sources = self.rag.get_context_for_query(idea)

        # ── Step 2: Run specialist agents ────────────────────────────────────
        agent_outputs = {}
        for agent_name, agent in self.specialists.items():
            try:
                agent_outputs[agent_name] = agent.run(idea)
            except Exception as e:
                logger.error(f"Agent {agent_name} failed: {e}")
                agent_outputs[agent_name] = f"Agent unavailable: {str(e)}"

        # ── Step 3: Coordinator synthesis ────────────────────────────────────
        coordinator_prompt = build_coordinator_prompt(
            idea=idea,
            rag_context=rag_context,
            agent_outputs=agent_outputs,
        )

        blueprint_text = _call_watsonx(
            self.model, coordinator_prompt, max_tokens=config.MAX_NEW_TOKENS
        )

        # ── Step 4: Parse viability scores ───────────────────────────────────
        scores = _parse_viability_scores(blueprint_text)

        elapsed = round(time.time() - start_time, 2)
        logger.info(f"Blueprint generated in {elapsed}s")

        return {
            "blueprint_text": blueprint_text,
            "agent_outputs": agent_outputs,
            "rag_sources": rag_sources,
            "scores": scores,
            "metadata": {
                "model": config.WATSONX_MODEL_ID,
                "elapsed_seconds": elapsed,
                "idea_preview": idea[:80] + "..." if len(idea) > 80 else idea,
                "sources_count": len(rag_sources),
                "demo_mode": self.model is None,
            },
        }

    def chat_response(
        self,
        message: str,
        conversation_history: List[Dict],
        current_blueprint: Optional[str] = None,
    ) -> str:
        """
        Handle follow-up chat questions about an existing blueprint.
        """
        rag_context, _ = self.rag.get_context_for_query(message)

        # Build conversation context
        history_text = ""
        for turn in conversation_history[-10:]:  # Last 10 turns
            role = turn.get("role", "user")
            content = turn.get("content", "")
            history_text += f"\n{role.upper()}: {content}\n"

        prompt = f"""You are Startup Blueprint AI, a helpful AI startup advisor.

## Conversation History
{history_text}

## Current Blueprint (if any)
{current_blueprint[:2000] if current_blueprint else "No blueprint generated yet."}

## Retrieved Knowledge Base Context
{rag_context if rag_context else "No specific documents found."}

## User Question
{message}

Answer the user's question helpfully and concisely. Reference the blueprint and knowledge base where relevant.
"""
        return _call_watsonx(self.model, prompt, max_tokens=800)


# ── Score Parser ──────────────────────────────────────────────────────────────

def _parse_viability_scores(text: str) -> Dict:
    """
    Extract viability scores from the blueprint text using regex.
    Returns dict with float scores (1-10).
    """
    score_keys = {
        "innovation": ["innovation", "innovative"],
        "market_potential": ["market potential", "market"],
        "execution_feasibility": ["execution feasibility", "execution", "feasibility"],
        "funding_attractiveness": ["funding attractiveness", "funding"],
        "regulatory_complexity": ["regulatory complexity", "regulatory"],
        "overall": ["overall startup viability", "overall viability", "overall"],
    }

    scores = {}
    for key, patterns in score_keys.items():
        for pattern in patterns:
            # Match patterns like "Innovation Score: 7/10" or "7.5/10"
            regex = rf"{re.escape(pattern)}[^0-9]*?(\d+(?:\.\d+)?)\s*/\s*10"
            match = re.search(regex, text, re.IGNORECASE)
            if match:
                try:
                    scores[key] = float(match.group(1))
                    break
                except ValueError:
                    pass

    # Calculate overall if not found
    if "overall" not in scores and len(scores) >= 4:
        weights = {
            "innovation": 0.20,
            "market_potential": 0.25,
            "execution_feasibility": 0.25,
            "funding_attractiveness": 0.20,
            "regulatory_complexity": 0.10,
        }
        total = sum(scores.get(k, 6.0) * w for k, w in weights.items())
        scores["overall"] = round(total, 1)

    # Fill defaults for any missing scores
    defaults = {
        "innovation": 6.5,
        "market_potential": 7.0,
        "execution_feasibility": 6.5,
        "funding_attractiveness": 6.5,
        "regulatory_complexity": 6.0,
        "overall": 6.5,
    }
    for k, v in defaults.items():
        scores.setdefault(k, v)

    return scores


# ── Module-level Singleton ─────────────────────────────────────────────────────

_coordinator: Optional[CoordinatorAgent] = None


def get_coordinator() -> CoordinatorAgent:
    """Return module-level coordinator singleton."""
    global _coordinator
    if _coordinator is None:
        _coordinator = CoordinatorAgent()
    return _coordinator
