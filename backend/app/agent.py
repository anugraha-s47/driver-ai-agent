from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import ValidationError

from backend.app.config import Settings, get_settings
from backend.app.drive_service import MIME_ALIASES, escape_drive_literal
from backend.app.models import ChatMessage, DriveFile, SearchPlan


SYSTEM_PROMPT = """You are a Google Drive file discovery assistant.
Convert the user's latest request into a Google Drive API files.list q expression.
Return strict JSON with keys q, explanation, and page_size.
Use Drive query syntax such as:
- name contains 'invoice'
- mimeType = 'application/pdf'
- mimeType contains 'image/'
- fullText contains 'budget'
- modifiedTime > '2026-05-01T00:00:00'
Do not include folder scoping or trashed filters. The backend adds those.
"""


@tool
def drive_search_tool(q: str, page_size: int = 10) -> str:
    """Search Google Drive using a files.list q expression."""
    return json.dumps({"q": q, "page_size": page_size})


class DriveAgent:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.llm = self._build_llm()

    def plan_search(self, message: str, history: list[ChatMessage] | None = None) -> SearchPlan:
        if self.llm:
            try:
                return self._plan_with_llm(message, history or [])
            except Exception:
                return build_fallback_plan(message)
        return build_fallback_plan(message)

    def build_answer(self, plan: SearchPlan, results: list[DriveFile]) -> str:
        if not results:
            return (
                "I could not find matching files. "
                f"I searched Drive with `{plan.q}`. Try a broader name, file type, or content phrase."
            )

        noun = "file" if len(results) == 1 else "files"
        lines = [f"I found {len(results)} matching {noun} using `{plan.q}`:"]
        for item in results:
            link = item.web_view_link or f"https://drive.google.com/file/d/{item.id}/view"
            modified = f" - modified {item.modified_time[:10]}" if item.modified_time else ""
            lines.append(f"- [{item.name}]({link}){modified}")
        return "\n".join(lines)

    def _build_llm(self):
        provider = self.settings.llm_provider
        if provider == "groq" and self.settings.groq_api_key:
            from langchain_groq import ChatGroq

            return ChatGroq(
                api_key=self.settings.groq_api_key,
                model=self.settings.llm_model or "llama-3.3-70b-versatile",
                temperature=0,
            )
        if provider == "gemini" and self.settings.google_api_key:
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(
                google_api_key=self.settings.google_api_key,
                model=self.settings.llm_model or "gemini-1.5-flash",
                temperature=0,
            )
        if self.settings.openai_api_key:
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(
                api_key=self.settings.openai_api_key,
                model=self.settings.llm_model or "gpt-4o-mini",
                temperature=0,
            )
        return None

    def _plan_with_llm(self, message: str, history: list[ChatMessage]) -> SearchPlan:
        transcript = "\n".join(f"{item.role}: {item.content}" for item in history[-6:])
        prompt = f"Conversation history:\n{transcript}\n\nLatest user request: {message}"
        response = self.llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        content = response.content if isinstance(response.content, str) else json.dumps(response.content)
        payload = _extract_json(content)
        try:
            return SearchPlan.model_validate(payload)
        except ValidationError:
            return build_fallback_plan(message)


def _extract_json(content: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", content, flags=re.DOTALL)
    if not match:
        raise ValueError("LLM did not return JSON.")
    return json.loads(match.group(0))


def build_fallback_plan(message: str) -> SearchPlan:
    text = message.lower()
    clauses: list[str] = []

    mime_clause = _mime_clause(text)
    if mime_clause:
        clauses.append(mime_clause)

    date_clause = _date_clause(text)
    if date_clause:
        clauses.append(date_clause)

    quoted = re.findall(r'"([^"]+)"|' + r"'([^']+)'", message)
    phrases = [a or b for a, b in quoted]
    if phrases:
        phrase = escape_drive_literal(phrases[0].strip())
        clauses.append(f"(name contains '{phrase}' or fullText contains '{phrase}')")
    else:
        keywords = _keywords(text)
        if keywords:
            term = escape_drive_literal(" ".join(keywords[:4]))
            clauses.append(f"(name contains '{term}' or fullText contains '{term}')")

    q = " and ".join(clauses) if clauses else "name contains ''"
    return SearchPlan(q=q, explanation="Generated with deterministic fallback planner.", page_size=10)


def _mime_clause(text: str) -> str | None:
    for label, mime_type in MIME_ALIASES.items():
        if re.search(rf"\b{re.escape(label)}\b", text):
            if mime_type.endswith("/"):
                return f"mimeType contains '{mime_type}'"
            return f"mimeType = '{mime_type}'"
    return None


def _date_clause(text: str) -> str | None:
    now = datetime.now(timezone.utc)
    if "last week" in text:
        since = now - timedelta(days=7)
    elif "last month" in text:
        since = now - timedelta(days=30)
    elif "today" in text:
        since = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif "yesterday" in text:
        since = now - timedelta(days=1)
    else:
        return None
    return f"modifiedTime > '{since.strftime('%Y-%m-%dT%H:%M:%S')}'"


def _keywords(text: str) -> list[str]:
    stopwords = {
        "a",
        "about",
        "all",
        "and",
        "by",
        "containing",
        "file",
        "files",
        "find",
        "for",
        "from",
        "in",
        "inside",
        "locate",
        "me",
        "of",
        "on",
        "search",
        "show",
        "the",
        "to",
        "with",
    }
    words = re.findall(r"[a-z0-9][a-z0-9_-]*", text)
    return [word for word in words if word not in stopwords and word not in MIME_ALIASES]
