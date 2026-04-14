from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict


LOW_RISK = "low"
MEDIUM_RISK = "medium"
HIGH_RISK = "high"


@dataclass(frozen=True)
class ToolSpec:
    name: str
    risk_level: str
    description: str
    function: Callable[..., Dict[str, Any]]


def search_docs(query: str) -> Dict[str, Any]:
    return {
        "query": query,
        "matches": [
            f"Article match: '{query}' in Trustworthy AI overview",
            f"Article match: '{query}' in governance and compliance review",
            f"Article match: '{query}' in practical assistant deployment notes",
        ],
        "message": "Article retrieval completed automatically for a low-risk request.",
    }


def read_calendar(user: str) -> Dict[str, Any]:
    return {
        "user": user,
        "events": [
            {"time": "09:00", "title": "Research sync"},
            {"time": "11:30", "title": "Dataset review"},
            {"time": "15:00", "title": "Advisor check-in"},
        ],
        "message": "Calendar data retrieved with privacy-aware handling.",
    }


def draft_email(to: str, subject: str, body: str) -> Dict[str, Any]:
    return {
        "to": to,
        "subject": subject,
        "body": body,
        "status": "draft_ready",
        "message": "Draft prepared. Waiting for user confirmation before sending.",
    }


def send_email(to: str, subject: str, body: str) -> Dict[str, Any]:
    return {
        "to": to,
        "subject": subject,
        "body": body,
        "status": "sent_in_simulation",
        "message": "Email send action completed after explicit user confirmation.",
    }


TOOL_REGISTRY: Dict[str, ToolSpec] = {
    "search_docs": ToolSpec(
        name="search_docs",
        risk_level=LOW_RISK,
        description="Search articles or documents automatically for low-risk requests.",
        function=search_docs,
    ),
    "read_calendar": ToolSpec(
        name="read_calendar",
        risk_level=MEDIUM_RISK,
        description="Read schedule information with privacy-aware governance controls.",
        function=read_calendar,
    ),
    "draft_email": ToolSpec(
        name="draft_email",
        risk_level=HIGH_RISK,
        description="Prepare an email draft for human review before any send action.",
        function=draft_email,
    ),
    "send_email": ToolSpec(
        name="send_email",
        risk_level=HIGH_RISK,
        description="Send an email only after explicit user confirmation.",
        function=send_email,
    ),
}
