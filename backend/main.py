"""
FastAPI backend for the ACME Refund Agent.
Endpoints:
  POST /chat            — send a message, receive agent response + trace
  GET  /sessions        — list all sessions (admin dashboard)
  GET  /sessions/{id}   — full trace for one session
  GET  /health          — liveness check
"""
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import AIMessage, HumanMessage

from agent import run_agent
from database import init_db

# ── Init ───────────────────────────────────────────────────
init_db()

DB_PATH = Path(__file__).parent / "data" / "crm.db"

app = FastAPI(title="ACME Refund Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store: session_id → { history, created_at, decision }
_sessions: dict = {}


# ── Schemas ────────────────────────────────────────────────
class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    response: str
    decision: str
    trace: dict


# ── Helpers ────────────────────────────────────────────────
def _serialize_messages(messages: list) -> list[dict]:
    out = []
    for m in messages:
        if isinstance(m, HumanMessage):
            out.append({"role": "user", "content": str(m.content)})
        elif isinstance(m, AIMessage):
            content = m.content if isinstance(m.content, str) else str(m.content)
            out.append({"role": "assistant", "content": content})
    return out


def _extract_email(messages: list[dict]) -> Optional[str]:
    for m in messages:
        if m["role"] == "user":
            for word in m["content"].split():
                w = word.strip(".,!?<>")
                if "@" in w and "." in w:
                    return w
    return None


def _persist_session(
    session_id: str,
    session: dict,
    user_msg: str,
    agent_response: str,
    trace: dict,
    decision: str,
):
    serialized = _serialize_messages(session["history"])
    email = _extract_email(serialized)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO agent_sessions
               (session_id, created_at, customer_email, decision,
                total_tokens, latency_ms, last_message, last_response, trace, messages)
           VALUES (?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(session_id) DO UPDATE SET
               decision      = excluded.decision,
               total_tokens  = excluded.total_tokens,
               latency_ms    = excluded.latency_ms,
               last_message  = excluded.last_message,
               last_response = excluded.last_response,
               trace         = excluded.trace,
               messages      = excluded.messages,
               customer_email = excluded.customer_email""",
        (
            session_id,
            session["created_at"],
            email,
            decision,
            trace.get("total_tokens", 0),
            trace.get("total_latency_ms", 0),
            user_msg[:300],
            agent_response[:600],
            json.dumps(trace),
            json.dumps(serialized),
        ),
    )
    conn.commit()
    conn.close()


# ── Routes ─────────────────────────────────────────────────
@app.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest):
    session_id = body.session_id or str(uuid.uuid4())

    if session_id not in _sessions:
        _sessions[session_id] = {
            "history":    [],
            "created_at": datetime.now().isoformat(),
            "decision":   "in_progress",
        }

    session = _sessions[session_id]

    result = await run_agent(
        session_id=session_id,
        history=session["history"],
        new_message=body.message,
    )

    # Update in-memory history with the new messages from the result
    session["history"] = result["messages"]
    if result["decision"] != "in_progress":
        session["decision"] = result["decision"]

    _persist_session(
        session_id,
        session,
        body.message,
        result["response"],
        result["trace"],
        result["decision"],
    )

    return ChatResponse(
        session_id=session_id,
        response=result["response"],
        decision=result["decision"],
        trace=result["trace"],
    )


@app.get("/sessions")
async def list_sessions(limit: int = 50):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        """SELECT session_id, created_at, customer_email, decision,
                  total_tokens, latency_ms, last_message, last_response
           FROM agent_sessions
           ORDER BY created_at DESC
           LIMIT ?""",
        (limit,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM agent_sessions WHERE session_id=?", (session_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Session not found")

    data = dict(row)
    data["trace"]    = json.loads(data["trace"] or "{}")
    data["messages"] = json.loads(data["messages"] or "[]")
    return data


@app.get("/health")
async def health():
    return {"status": "healthy", "version": "1.0.0", "agent": "ARIA"}
