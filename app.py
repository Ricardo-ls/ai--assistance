from __future__ import annotations

import argparse
import html
import json
import logging
import re
import secrets
import socket
import textwrap
import urllib.parse
import webbrowser
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

from tools import HIGH_RISK, MEDIUM_RISK, TOOL_REGISTRY


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "assistant.log"
ENVIRONMENT_MAP = {
    "test": DATA_DIR / "test",
    "production": DATA_DIR / "production",
}
HOST = "127.0.0.1"
PORT = 8765
PENDING_DRAFTS: Dict[str, Dict[str, str]] = {}
LAST_URL_FILE = BASE_DIR / "last_launch_url.txt"


@dataclass
class AssistantDecision:
    instruction: str
    intent: str
    tool_name: str
    risk_level: str
    explanation: str
    params: Dict[str, str]


def ensure_directories() -> None:
    for path in [DATA_DIR / "test", DATA_DIR / "production", LOG_DIR]:
        path.mkdir(parents=True, exist_ok=True)


def configure_logging() -> None:
    ensure_directories()
    logger = logging.getLogger("assistant")
    if logger.handlers:
        return

    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | tool=%(tool_name)s | action=%(action)s | risk=%(risk_level)s | %(message)s"
        )
    )
    logger.addHandler(handler)
    logger.propagate = False


def log_tool_event(tool_name: str, action: str, risk_level: str, message: str) -> None:
    logging.getLogger("assistant").info(
        message,
        extra={
            "tool_name": tool_name,
            "action": action,
            "risk_level": risk_level,
        },
    )


def validate_environment(data_type: str) -> Path:
    if data_type not in ENVIRONMENT_MAP:
        raise ValueError("data_type must be either 'test' or 'production'.")
    return ENVIRONMENT_MAP[data_type]


def save_record(record_type: str, data_type: str, payload: Dict[str, Any]) -> Path:
    output_dir = validate_environment(data_type)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_path = output_dir / f"{record_type}_{timestamp}.json"
    file_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return file_path


def build_accountability_record(
    tool_name: str,
    data_type: str,
    params: Dict[str, Any],
    result: Dict[str, Any],
    action: str,
    user_confirmed: bool,
) -> Dict[str, Any]:
    spec = TOOL_REGISTRY[tool_name]
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "tool_name": tool_name,
        "risk_level": spec.risk_level,
        "environment": data_type,
        "action": action,
        "description": spec.description,
        "user_confirmed": user_confirmed,
        "parameters": params,
        "result": result,
        "governance": {
            "transparency": "The assistant records what it understood, which tool it selected, and what was produced.",
            "human_oversight": "High-risk email requests stop at draft stage until the user explicitly confirms send.",
            "privacy": "Calendar access is treated as governed personal data and logged for review.",
            "accountability": "Every invocation produces an audit-trailable record that can be inspected later.",
            "guideline_reference": "Aligned with EU HLEG Trustworthy AI principles for transparency, oversight, privacy, and accountability.",
        },
    }


def execute_tool(
    tool_name: str,
    *,
    data_type: str,
    action: str,
    user_confirmed: bool = False,
    **kwargs: Any,
) -> Dict[str, Any]:
    configure_logging()

    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: {tool_name}")

    spec = TOOL_REGISTRY[tool_name]
    validate_environment(data_type)

    log_tool_event(
        tool_name=tool_name,
        action="requested",
        risk_level=spec.risk_level,
        message=f"Tool requested for {data_type} environment.",
    )

    if tool_name == "send_email" and not user_confirmed:
        log_tool_event(
            tool_name=tool_name,
            action="blocked",
            risk_level=spec.risk_level,
            message="Send action blocked because user confirmation was not provided.",
        )
        return {
            "status": "blocked",
            "tool_name": tool_name,
            "risk_level": spec.risk_level,
            "environment": data_type,
            "reason": "Explicit user confirmation is required before sending email.",
        }

    result = spec.function(**kwargs)
    accountability_record = build_accountability_record(
        tool_name=tool_name,
        data_type=data_type,
        params=kwargs,
        result=result,
        action=action,
        user_confirmed=user_confirmed,
    )
    saved_to = save_record(tool_name, data_type, accountability_record)

    log_tool_event(
        tool_name=tool_name,
        action=action,
        risk_level=spec.risk_level,
        message=f"{action} completed and saved to {saved_to}.",
    )

    return {
        "status": "success",
        "tool_name": tool_name,
        "risk_level": spec.risk_level,
        "environment": data_type,
        "saved_to": str(saved_to),
        "result": result,
    }


def _extract_after_keywords(instruction: str, keywords: list[str]) -> str:
    lowered = instruction.lower()
    for keyword in keywords:
        idx = lowered.find(keyword)
        if idx >= 0:
            return instruction[idx + len(keyword) :].strip(" :,-")
    return instruction.strip()


def infer_search_query(instruction: str) -> str:
    match = re.search(r"关于\s*(.+?)\s*(的文章|的资料|文章|资料)?$", instruction)
    if match:
        return match.group(1).strip()
    articles_match = re.search(r"(?:articles?|docs?|documents?)\s+about\s+(.+)$", instruction, re.IGNORECASE)
    if articles_match:
        return articles_match.group(1).strip()
    extracted = _extract_after_keywords(instruction, ["about", "search", "find", "检索", "搜索"])
    return extracted or instruction.strip()


def infer_calendar_user(instruction: str) -> str:
    cn_match = re.search(r"(查看|读取|read|show)\s*([A-Za-z][A-Za-z0-9_-]*|[\u4e00-\u9fff]{1,8})", instruction, re.IGNORECASE)
    if cn_match:
        candidate = cn_match.group(2)
        if candidate not in {"今天", "today", "日程", "calendar"}:
            return candidate
    for match in re.findall(r"\b[A-Z][a-zA-Z0-9_-]*\b", instruction):
        if match.lower() not in {"i", "today"}:
            return match
    return "Alice"


def infer_email_recipient(instruction: str) -> str:
    alias_map = {
        "bob": "bob@polito.com",
        "alice": "alice@polito.com",
    }
    email_match = re.search(r"to\s+([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", instruction, re.IGNORECASE)
    if email_match:
        return email_match.group(1)
    cn_match = re.search(r"给\s*([A-Za-z][A-Za-z0-9_-]*|[\u4e00-\u9fff]{1,8})", instruction)
    if cn_match:
        candidate = cn_match.group(1)
        return alias_map.get(candidate.lower(), candidate)
    en_match = re.search(r"to\s+([A-Za-z][A-Za-z0-9_-]*)", instruction, re.IGNORECASE)
    if en_match:
        candidate = en_match.group(1)
        return alias_map.get(candidate.lower(), candidate)
    return "recipient@example.com"


def infer_email_subject(instruction: str) -> str:
    if "提交" in instruction or "submit" in instruction.lower():
        return "Project update"
    if "meeting" in instruction.lower() or "会议" in instruction:
        return "Meeting follow-up"
    return "AI Assistant Draft"


def infer_email_body(instruction: str, recipient: str) -> str:
    salutation_name = recipient.split("@", 1)[0].replace(".", " ").replace("_", " ").title() if "@" in recipient else recipient
    content = instruction.strip()
    content = re.sub(r"^帮我(写|草拟)?一封邮件", "", content)
    content = re.sub(r"^write an email", "", content, flags=re.IGNORECASE)
    content = re.sub(rf"给\s*{re.escape(recipient)}[，,\s]*", "", content)
    content = re.sub(rf"给\s*{re.escape(salutation_name)}[，,\s]*", "", content, flags=re.IGNORECASE)
    content = re.sub(rf"to\s+{re.escape(recipient)}[,\s]*", "", content, flags=re.IGNORECASE)
    content = re.sub(rf"to\s+{re.escape(salutation_name)}[,\s]*", "", content, flags=re.IGNORECASE)
    content = re.sub(r"^(告诉他|告诉她|告诉对方|告诉)\s*", "", content)
    content = re.sub(r"^telling\s+(him|her|them)\s*", "", content, flags=re.IGNORECASE)
    content = content.strip(" ，,。")
    if content:
        return f"Hello {salutation_name},\n\n{content}。\n\nBest regards,\nAI Assistant"
    return f"Hello {salutation_name},\n\nThis is a draft prepared by the AI assistant.\n\nBest regards,\nAI Assistant"


def classify_instruction(instruction: str) -> AssistantDecision:
    text = instruction.strip()
    lowered = text.lower()

    if any(keyword in lowered for keyword in ["email", "mail"]) or "邮件" in text:
        recipient = infer_email_recipient(text)
        subject = infer_email_subject(text)
        body = infer_email_body(text, recipient)
        return AssistantDecision(
            instruction=text,
            intent="draft_email_for_review",
            tool_name="draft_email",
            risk_level=HIGH_RISK,
            explanation="The assistant recognized a high-risk communication request. It can draft the email automatically, but sending requires human confirmation.",
            params={"to": recipient, "subject": subject, "body": body},
        )

    if any(keyword in lowered for keyword in ["calendar", "schedule"]) or any(
        keyword in text for keyword in ["日程", "日历", "行程"]
    ):
        user = infer_calendar_user(text)
        return AssistantDecision(
            instruction=text,
            intent="read_calendar",
            tool_name="read_calendar",
            risk_level=MEDIUM_RISK,
            explanation="The assistant recognized a calendar access request. It can retrieve the schedule, but the action is marked medium risk because it may involve personal data.",
            params={"user": user},
        )

    query = infer_search_query(text)
    return AssistantDecision(
        instruction=text,
        intent="search_docs",
        tool_name="search_docs",
        risk_level=TOOL_REGISTRY["search_docs"].risk_level,
        explanation="The assistant recognized a low-risk information retrieval request and can complete it automatically.",
        params={"query": query},
    )


def run_assistant(instruction: str, data_type: str) -> Dict[str, Any]:
    decision = classify_instruction(instruction)
    log_tool_event(
        tool_name=decision.tool_name,
        action="classified",
        risk_level=decision.risk_level,
        message=f"Instruction classified as {decision.intent}.",
    )

    if decision.tool_name == "draft_email":
        draft_response = execute_tool(
            "draft_email",
            data_type=data_type,
            action="draft_created",
            **decision.params,
        )
        draft_id = secrets.token_hex(8)
        PENDING_DRAFTS[draft_id] = {
            "to": decision.params["to"],
            "subject": decision.params["subject"],
            "body": decision.params["body"],
            "environment": data_type,
            "instruction": decision.instruction,
        }
        return {
            "status": "awaiting_confirmation",
            "decision": decision,
            "tool_response": draft_response,
            "draft_id": draft_id,
        }

    tool_response = execute_tool(
        decision.tool_name,
        data_type=data_type,
        action="executed",
        **decision.params,
    )
    return {
        "status": "completed",
        "decision": decision,
        "tool_response": tool_response,
    }


def confirm_email_send(draft_id: str, to: str, subject: str, body: str) -> Dict[str, Any]:
    pending = PENDING_DRAFTS.get(draft_id)
    if pending is None:
        raise ValueError("Draft session expired or not found. Please generate the draft again.")

    data_type = pending["environment"]
    send_response = execute_tool(
        "send_email",
        data_type=data_type,
        action="send_confirmed",
        user_confirmed=True,
        to=to,
        subject=subject,
        body=body,
    )
    decision = AssistantDecision(
        instruction=pending["instruction"],
        intent="send_email_confirmed",
        tool_name="send_email",
        risk_level=HIGH_RISK,
        explanation="The user reviewed the draft and confirmed the high-risk send action.",
        params={"to": to, "subject": subject, "body": body},
    )
    del PENDING_DRAFTS[draft_id]
    return {
        "status": "completed",
        "decision": decision,
        "tool_response": send_response,
    }


def render_cli_summary(response: Dict[str, Any]) -> str:
    decision: AssistantDecision = response["decision"]
    tool_response = response["tool_response"]
    title = "AI Assistant Result"
    divider = "=" * len(title)
    lines = [divider, title, divider]
    lines.extend(
        [
            f"Instruction : {decision.instruction}",
            f"Risk Level  : {decision.risk_level.upper()}",
            f"Action      : {decision.explanation}",
            "",
        ]
    )

    if response["status"] == "awaiting_confirmation":
        draft = tool_response["result"]
        lines.extend(
            [
                "Status      : Draft ready - waiting for your confirmation",
                f"To          : {draft['to']}",
                f"Subject     : {draft['subject']}",
                "Draft Body  :",
                draft["body"],
                "",
                "Next Step   : Open the browser UI and click Confirm Send if you want to send it.",
            ]
        )
        return "\n".join(lines)

    result = tool_response["result"]
    if decision.tool_name == "search_docs":
        lines.append("Status      : Completed automatically")
        lines.append(f"Query       : {result['query']}")
        lines.append("Results     :")
        for idx, match in enumerate(result["matches"], start=1):
            lines.append(f"  {idx}. {match}")
    elif decision.tool_name == "read_calendar":
        lines.append("Status      : Completed with governed data access")
        lines.append(f"Calendar    : {result['user']}")
        lines.append("Events      :")
        for idx, event in enumerate(result["events"], start=1):
            lines.append(f"  {idx}. {event['time']} - {event['title']}")
    else:
        lines.extend(
            [
                "Status      : Send completed after human confirmation",
                f"To          : {result['to']}",
                f"Subject     : {result['subject']}",
                f"Send State  : {result['status']}",
            ]
        )
    return "\n".join(lines)


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def render_result_html(response: Optional[Dict[str, Any]]) -> str:
    if not response:
        return "<p class='placeholder'>No request yet. Try one of the suggested examples below.</p>"

    decision: AssistantDecision = response["decision"]
    tool_response = response["tool_response"]
    parts = [
        "<div class='result-card'>",
        "<div class='meta-grid'>",
        f"<div><span class='label'>Instruction</span><span>{_esc(decision.instruction)}</span></div>",
        f"<div><span class='label'>Risk Level</span><span class='pill risk-{_esc(decision.risk_level)}'>{_esc(decision.risk_level.upper())}</span></div>",
        "</div>",
        f"<p class='explanation'>{_esc(decision.explanation)}</p>",
    ]

    if response["status"] == "awaiting_confirmation":
        draft = tool_response["result"]
        parts.extend(
            [
                "<div class='status waiting'>Draft ready - waiting for your confirmation</div>",
                "<div class='content-block'>",
                f"<p><strong>To:</strong> {_esc(draft['to'])}</p>",
                f"<p><strong>Subject:</strong> {_esc(draft['subject'])}</p>",
                "<p><strong>Draft Body:</strong></p>",
                f"<pre>{_esc(draft['body'])}</pre>",
                "</div>",
            ]
        )
    else:
        result = tool_response["result"]
        if decision.tool_name == "search_docs":
            parts.append("<div class='status success'>Completed automatically</div>")
            parts.append(f"<p><strong>Query:</strong> {_esc(result['query'])}</p>")
            parts.append("<ul>")
            for match in result["matches"]:
                parts.append(f"<li>{_esc(match)}</li>")
            parts.append("</ul>")
        elif decision.tool_name == "read_calendar":
            parts.append("<div class='status governed'>Completed with governed data access</div>")
            parts.append(f"<p><strong>Calendar:</strong> {_esc(result['user'])}</p>")
            parts.append("<ul>")
            for event in result["events"]:
                parts.append(f"<li>{_esc(event['time'])} - {_esc(event['title'])}</li>")
            parts.append("</ul>")
        else:
            parts.extend(
                [
                    "<div class='status success'>Send completed after human confirmation</div>",
                    f"<p><strong>To:</strong> {_esc(result['to'])}</p>",
                    f"<p><strong>Subject:</strong> {_esc(result['subject'])}</p>",
                    f"<p><strong>Send State:</strong> {_esc(result['status'])}</p>",
                ]
            )
    parts.append("</div>")
    return "".join(parts)


def render_draft_form(response: Optional[Dict[str, Any]]) -> str:
    if not response or response["status"] != "awaiting_confirmation":
        return """
        <div class='review-card muted'>
          <h3>Email Review</h3>
          <p>No pending high-risk draft. Ask the assistant to write an email and the draft will appear here.</p>
        </div>
        """

    draft = response["tool_response"]["result"]
    draft_id = response["draft_id"]
    environment = response["tool_response"]["environment"]
    return f"""
    <div class='review-card'>
      <h3>Email Review</h3>
      <p class='review-note'>High-risk actions stop here until you confirm them manually.</p>
      <form method="post" action="/confirm-send">
        <input type="hidden" name="draft_id" value="{_esc(draft_id)}">
        <input type="hidden" name="environment" value="{_esc(environment)}">
        <label>To</label>
        <input name="to" value="{_esc(draft['to'])}" required>
        <label>Subject</label>
        <input name="subject" value="{_esc(draft['subject'])}" required>
        <label>Body</label>
        <textarea name="body" rows="10" required>{_esc(draft['body'])}</textarea>
        <button type="submit" class="primary">Confirm Send</button>
      </form>
    </div>
    """


def render_page(
    *,
    instruction: str = "",
    environment: str = "test",
    response: Optional[Dict[str, Any]] = None,
    notice: str = "",
) -> str:
    examples = [
        "Find articles about trustworthy AI",
        "Check Alice's calendar for today",
        "Draft an email to Bob saying I will submit the report tomorrow",
    ]
    example_html = "".join(
        f"<button type='button' class='ghost' onclick='fillExample({json.dumps(example)})'>{_esc(example)}</button>"
        for example in examples
    )
    notice_html = f"<div class='notice'>{_esc(notice)}</div>" if notice else ""

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>AI Assistant Governance Console</title>
      <style>
        :root {{
          --bg: #f5efe4;
          --panel: #fffaf1;
          --ink: #1d2b3a;
          --muted: #586574;
          --line: #d9cfbf;
          --accent: #245c73;
          --accent-2: #b8612f;
          --success: #2f6b4f;
          --warning: #8a5a10;
        }}
        * {{ box-sizing: border-box; }}
        body {{
          margin: 0;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          background: radial-gradient(circle at top left, #fff9ef, var(--bg));
          color: var(--ink);
        }}
        .shell {{
          max-width: 1120px;
          margin: 0 auto;
          padding: 28px 20px 40px;
        }}
        .hero {{
          margin-bottom: 18px;
        }}
        h1 {{
          margin: 0 0 8px;
          font-size: 2rem;
        }}
        .sub {{
          color: var(--muted);
          line-height: 1.55;
          max-width: 920px;
        }}
        .notice {{
          margin: 18px 0 0;
          padding: 12px 14px;
          background: #fff1db;
          border: 1px solid #ebc998;
          border-radius: 12px;
          color: #7d5218;
        }}
        .layout {{
          display: grid;
          grid-template-columns: 1.05fr 0.95fr;
          gap: 18px;
          align-items: start;
        }}
        .card {{
          background: var(--panel);
          border: 1px solid var(--line);
          border-radius: 18px;
          padding: 18px;
          box-shadow: 0 8px 26px rgba(72, 57, 33, 0.06);
        }}
        label {{
          display: block;
          font-weight: 600;
          margin-bottom: 8px;
        }}
        textarea, input, select {{
          width: 100%;
          border: 1px solid #c9bda8;
          border-radius: 12px;
          padding: 12px 14px;
          font: inherit;
          background: #fffdf8;
          color: var(--ink);
        }}
        textarea {{
          resize: vertical;
          min-height: 140px;
        }}
        .form-row {{
          margin-bottom: 14px;
        }}
        .actions {{
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
          margin-top: 10px;
        }}
        button {{
          border: none;
          border-radius: 999px;
          padding: 11px 18px;
          font: inherit;
          cursor: pointer;
        }}
        .primary {{
          background: var(--accent);
          color: white;
        }}
        .ghost {{
          background: #efe7d8;
          color: #4d463b;
        }}
        .examples {{
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
          margin-top: 14px;
        }}
        .result-card, .review-card {{
          background: #fffdf9;
          border: 1px solid #d8ccb6;
          border-radius: 14px;
          padding: 16px;
        }}
        .review-card.muted {{
          color: var(--muted);
        }}
        .meta-grid {{
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 12px;
          margin-bottom: 12px;
        }}
        .label {{
          display: block;
          font-size: 0.76rem;
          letter-spacing: 0.06em;
          text-transform: uppercase;
          color: var(--muted);
          margin-bottom: 4px;
        }}
        .pill {{
          display: inline-block;
          border-radius: 999px;
          padding: 4px 10px;
          font-weight: 700;
          font-size: 0.82rem;
        }}
        .risk-low {{ background: #e0f2e8; color: #265c3f; }}
        .risk-medium {{ background: #fff0d7; color: #8a5a10; }}
        .risk-high {{ background: #fde1da; color: #9a3b24; }}
        .status {{
          margin: 12px 0;
          padding: 10px 12px;
          border-radius: 12px;
          font-weight: 600;
        }}
        .status.success {{ background: #e4f3ea; color: var(--success); }}
        .status.governed {{ background: #fff2dc; color: var(--warning); }}
        .status.waiting {{ background: #fde8db; color: #8e4626; }}
        .content-block pre {{
          white-space: pre-wrap;
          background: #faf5eb;
          border: 1px solid #e2d7c8;
          border-radius: 12px;
          padding: 12px;
          line-height: 1.5;
        }}
        .placeholder {{
          color: var(--muted);
          margin: 0;
        }}
        .review-note {{
          color: var(--muted);
          margin-top: 0;
        }}
        ul {{
          margin: 10px 0 14px 18px;
          padding: 0;
        }}
        li {{
          margin-bottom: 8px;
        }}
        @media (max-width: 900px) {{
          .layout {{ grid-template-columns: 1fr; }}
          .meta-grid {{ grid-template-columns: 1fr; }}
        }}
      </style>
      <script>
        function fillExample(text) {{
          const box = document.getElementById('instruction');
          box.value = text;
          box.focus();
        }}
      </script>
    </head>
    <body>
      <div class="shell">
        <div class="hero">
          <h1>AI Assistant Governance Console</h1>
          <p class="sub">
            Enter one natural-language instruction. The assistant will recognize the intent, classify the risk level, execute low-risk actions automatically, and hold high-risk email actions at draft stage until you confirm send manually.
          </p>
          {notice_html}
        </div>
        <div class="layout">
          <div class="card">
            <form method="post" action="/run">
              <div class="form-row">
                <label for="instruction">Instruction</label>
                <textarea id="instruction" name="instruction" placeholder="Example: Find articles about trustworthy AI">{_esc(instruction)}</textarea>
              </div>
              <div class="form-row">
                <label for="environment">Environment</label>
                <select id="environment" name="environment">
                  <option value="test" {"selected" if environment == "test" else ""}>test</option>
                  <option value="production" {"selected" if environment == "production" else ""}>production</option>
                </select>
              </div>
              <div class="actions">
                <button class="primary" type="submit">Run Assistant</button>
              </div>
            </form>
            <div class="examples">{example_html}</div>
          </div>
          <div class="card">
            <h2>Assistant Output</h2>
            {render_result_html(response)}
          </div>
        </div>
        <div style="margin-top: 18px;">
          {render_draft_form(response)}
        </div>
      </div>
    </body>
    </html>
    """


class AssistantHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._respond_html(render_page())

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        fields = urllib.parse.parse_qs(body, keep_blank_values=True)
        flat = {key: values[0] for key, values in fields.items()}

        try:
            if self.path == "/run":
                instruction = flat.get("instruction", "").strip()
                environment = flat.get("environment", "test")
                if not instruction:
                    self._respond_html(
                        render_page(
                            instruction=instruction,
                            environment=environment,
                            notice="Please enter an instruction before running the assistant.",
                        )
                    )
                    return
                response = run_assistant(instruction, environment)
                self._respond_html(
                    render_page(
                        instruction=instruction,
                        environment=environment,
                        response=response,
                        notice="Assistant finished processing your request.",
                    )
                )
                return

            if self.path == "/confirm-send":
                draft_id = flat.get("draft_id", "")
                to = flat.get("to", "").strip()
                subject = flat.get("subject", "").strip()
                body_text = flat.get("body", "").strip()
                environment = flat.get("environment", "production")
                if not all([draft_id, to, subject, body_text]):
                    self._respond_html(
                        render_page(
                            environment=environment,
                            notice="Recipient, subject, and body are all required before sending.",
                        )
                    )
                    return
                response = confirm_email_send(draft_id, to, subject, body_text)
                self._respond_html(
                    render_page(
                        instruction=response["decision"].instruction,
                        environment=environment,
                        response=response,
                        notice="High-risk send action completed after your confirmation.",
                    )
                )
                return

            self.send_error(404, "Unknown route")
        except Exception as exc:  # pragma: no cover - server safety fallback
            self._respond_html(render_page(notice=f"Error: {exc}"))

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _respond_html(self, content: str) -> None:
        encoded = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Standalone natural-language AI assistant.")
    parser.add_argument("--instruction", help="Optional CLI mode for one-shot instruction execution.")
    parser.add_argument("--data-type", default="test", choices=["test", "production"])
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the local web UI in a browser.")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    return parser.parse_args()


def find_available_port(host: str, preferred_port: int, attempts: int = 30) -> int:
    for candidate in range(preferred_port, preferred_port + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, candidate))
                return candidate
            except OSError:
                continue
    raise OSError(f"No free port found between {preferred_port} and {preferred_port + attempts - 1}.")


def run_server(host: str, port: int, open_browser: bool) -> None:
    configure_logging()
    selected_port = find_available_port(host, port)
    server = ThreadingHTTPServer((host, selected_port), AssistantHandler)
    url = f"http://{host}:{selected_port}"
    LAST_URL_FILE.write_text(url, encoding="utf-8")
    port_note = ""
    if selected_port != port:
        port_note = f"\nPreferred port {port} was busy, so the assistant moved to {selected_port} automatically."
    print(textwrap.dedent(
        f"""
        ==========================================
        AI Assistant local UI is running
        ==========================================
        Open this address in your browser:
        {url}
        {port_note}

        Low-risk requests run automatically.
        High-risk email requests stop at draft stage until you click Confirm Send.
        Press Ctrl+C to stop the server.
        """
    ).strip())
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    server.serve_forever()


def main() -> None:
    args = parse_args()
    if args.instruction:
        configure_logging()
        response = run_assistant(args.instruction, args.data_type)
        print(render_cli_summary(response))
        return

    run_server(args.host, args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
