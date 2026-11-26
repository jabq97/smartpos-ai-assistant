from datetime import datetime, timezone
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests

app = FastAPI(
    title="SmartPOS AI Troubleshooter",
    description="API local de diagnóstico técnico y automatización POS impulsada por Ollama",
    version="1.2.0",
)

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen2.5-coder:1.5b"
DB_PATH = "smartpos.db"


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS diagnoses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                system_type TEXT NOT NULL,
                issue_description TEXT NOT NULL,
                model_used TEXT NOT NULL,
                diagnosis TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_diagnosis(
    system_type: str,
    issue_description: str,
    model_used: str,
    diagnosis: str,
) -> int:
    created_at = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO diagnoses (system_type, issue_description, model_used, diagnosis, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (system_type, issue_description, model_used, diagnosis, created_at),
        )
        conn.commit()
        return cursor.lastrowid


init_db()


class TicketRequest(BaseModel):
    system_type: str = "Skytab / POS"
    issue_description: str
    model: str = DEFAULT_MODEL


@app.get("/")
def health_check():
    return {"status": "online", "service": "SmartPOS AI Troubleshooter"}


@app.get("/diagnoses")
def list_diagnoses(limit: int = 20):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, system_type, issue_description, model_used, diagnosis, created_at
            FROM diagnoses
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return {"count": len(rows), "items": [dict(row) for row in rows]}


@app.post("/diagnose")
def diagnose_issue(ticket: TicketRequest):
    prompt = f"""
You are a Senior POS & Network Technical Support Engineer.
Analyze the following technical issue and provide a structured, actionable troubleshooting guide.

System: {ticket.system_type}
Issue: {ticket.issue_description}

Respond clearly with:
1. Probable Root Cause
2. Step-by-Step Troubleshooting (from fastest to deepest check)
3. Suggested Customer Response (concise and professional)
"""

    payload = {
        "model": ticket.model,
        "prompt": prompt,
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()
        diagnosis_text = data.get("response", "").strip()
        record_id = save_diagnosis(
            system_type=ticket.system_type,
            issue_description=ticket.issue_description,
            model_used=ticket.model,
            diagnosis=diagnosis_text,
        )
        return {
            "id": record_id,
            "system": ticket.system_type,
            "model_used": ticket.model,
            "diagnosis": diagnosis_text,
        }
    except requests.exceptions.RequestException as e:
        raise HTTPException(
            status_code=503, detail=f"Error conectando con Ollama: {str(e)}"
        )

@app.get("/diagnoses/{diagnosis_id}")
def get_diagnosis(diagnosis_id: int):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT id, system_type, issue_description, model_used, diagnosis, created_at
            FROM diagnoses
            WHERE id = ?
            """,
            (diagnosis_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    return dict(row)    

