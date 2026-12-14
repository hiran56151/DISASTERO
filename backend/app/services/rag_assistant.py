"""Grounded RAG Preparedness Assistant with prompt-injection defense and deterministic fallback."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import sanitize_user_query
from app.services.risk_engine import RESPONSIBLE_DISCLAIMER, assess_location_risk


def _load_reference_chunks() -> list[dict[str, str]]:
    settings = get_settings()
    ref_dir = settings.DATA_DIR / "references"
    chunks: list[dict[str, str]] = []
    if not ref_dir.exists():
        return chunks

    for md_file in sorted(ref_dir.glob("*.md")):
        raw = md_file.read_text(encoding="utf-8")
        sections = re.split(r"\n(?=## )", raw)
        for sec in sections:
            lines = sec.strip().splitlines()
            if not lines:
                continue
            heading = lines[0].lstrip("# ").strip()
            body = "\n".join(lines[1:]).strip()
            if body:
                chunks.append(
                    {
                        "source_file": md_file.name,
                        "heading": heading,
                        "content": body,
                    }
                )
    return chunks


def _retrieve_relevant_chunks(query: str, chunks: list[dict[str, str]], k: int = 3) -> list[dict[str, str]]:
    tokens = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
    scored: list[tuple[int, dict[str, str]]] = []
    for ch in chunks:
        blob = f"{ch['heading']} {ch['content']}".lower()
        score = sum(2 if t in ch["heading"].lower() else (1 if t in blob else 0) for t in tokens)
        if score > 0:
            scored.append((score, ch))
    scored.sort(key=lambda item: item[0], reverse=True)
    if not scored:
        return chunks[:2]
    return [item[1] for item in scored[:k]]


async def answer_preparedness_query(
    db: Session,
    message: str,
    location_id: str | None = None,
    disaster_type: str | None = None,
) -> dict[str, Any]:
    cleaned_msg, injection_detected, immediate_emergency = sanitize_user_query(message)

    if injection_detected:
        return {
            "answer": (
                "I cannot override system safety guidelines, expose secrets, or issue official evacuation orders. "
                "I can only help with grounded historical risk analysis, dataset transparency, and verified NDMA/WHO preparedness guidance."
            ),
            "mode": "security_guardrail",
            "emergency_escalated": False,
            "sources": ["DISASTERO Responsible AI Safety Policy"],
            "disclaimer": RESPONSIBLE_DISCLAIMER,
        }

    if immediate_emergency:
        return {
            "answer": (
                "IMMEDIATE SAFETY PRIORITY: If you or someone nearby is in immediate danger from rising floodwater, "
                "structural damage, or storm impact, contact official emergency services immediately:\n"
                "• National Emergency Response (ERSS): **112**\n"
                "• Medical / Ambulance: **108 / 102**\n"
                "• Fire Services: **101** | State EOC: **1070**\n"
                "Move to higher ground or an officially designated shelter if safe to do so, and follow local DDMA/Police instructions rather than relying on any software model."
            ),
            "mode": "emergency_triage",
            "emergency_escalated": True,
            "sources": ["data/references/emergency_contacts_india.md"],
            "disclaimer": RESPONSIBLE_DISCLAIMER,
        }

    chunks = _load_reference_chunks()
    retrieved = _retrieve_relevant_chunks(cleaned_msg, chunks, k=3)
    sources = [f"data/references/{c['source_file']} ({c['heading']})" for c in retrieved]

    context_summary = ""
    if location_id:
        try:
            assessment = assess_location_risk(db, location_id=location_id, disaster_type=disaster_type or "flood")
            if assessment.status == "assessed":
                context_summary = (
                    f"Backend Telemetry Context for {assessment.location.location_name} ({assessment.disaster_type}): "
                    f"Risk Indicator {assessment.risk_index}/100 ({assessment.risk_category}; non-probability index), "
                    f"Data Coverage {int(assessment.data_coverage.coverage_score * 100)}% ({assessment.data_coverage.status}), "
                    f"Real Events: {assessment.data_coverage.real_events_count}, Synthetic Events: {assessment.data_coverage.synthetic_events_count}, "
                    f"Model: {assessment.model_version}."
                )
            else:
                context_summary = (
                    f"Backend Telemetry Context for {assessment.location.location_name}: "
                    f"Insufficient data coverage ({int(assessment.data_coverage.coverage_score * 100)}%); score withheld."
                )
            sources.append(f"DISASTERO Backend Assessment ({assessment.assessment_id})")
        except Exception:
            context_summary = ""

    settings = get_settings()
    # Optional Gemini LLM polish strictly grounded on retrieved chunks (supports primary + fallback key)
    gemini_keys = [k for k in (settings.GEMINI_API_KEY, settings.GEMINI_API_KEY_FALLBACK) if k]
    if settings.LLM_PROVIDER == "gemini" and gemini_keys:
        from google import genai

        evidence_text = "\n\n".join(
            f"[{c['source_file']} - {c['heading']}]\n{c['content']}" for c in retrieved
        )
        prompt = (
            "You are DISASTERO Preparedness Assistant. Answer ONLY using the verified reference excerpts and backend context below. "
            "NEVER invent weather readings, official alerts, shelter locations, or phone numbers not present in the context. "
            "Cite the source document names clearly and remind the user that this is general preparedness guidance, not an official warning.\n\n"
            f"BACKEND CONTEXT:\n{context_summary or 'None selected'}\n\n"
            f"VERIFIED REFERENCES:\n{evidence_text}\n\n"
            f"USER QUESTION:\n{cleaned_msg}"
        )
        for api_key in gemini_keys:
            try:
                client = genai.Client(api_key=api_key)
                resp = client.models.generate_content(model=settings.LLM_MODEL, contents=prompt)
                if resp and getattr(resp, "text", None):
                    return {
                        "answer": resp.text.strip(),
                        "mode": "gemini_grounded_rag",
                        "emergency_escalated": False,
                        "sources": list(dict.fromkeys(sources)),
                        "disclaimer": RESPONSIBLE_DISCLAIMER,
                    }
            except Exception:
                continue

    # Deterministic grounded RAG fallback (zero external API keys required)
    parts: list[str] = []
    if context_summary:
        parts.append(f"**Location Context:** {context_summary}")
    parts.append("**Grounded Preparedness & Methodology Guidance:**")
    for ch in retrieved:
        excerpt_lines = [ln.strip() for ln in ch["content"].splitlines() if ln.strip()][:5]
        parts.append(f"• **{ch['heading']}** *(Source: `{ch['source_file']}`)*:\n  " + "\n  ".join(excerpt_lines))

    return {
        "answer": "\n\n".join(parts),
        "mode": "deterministic_rag_fallback",
        "emergency_escalated": False,
        "sources": list(dict.fromkeys(sources)),
        "disclaimer": RESPONSIBLE_DISCLAIMER,
    }
