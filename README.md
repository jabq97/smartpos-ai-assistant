# SmartPOS AI Troubleshooter

Local AI-assisted technical support backend built with **FastAPI**, **Uvicorn**, **SQLite**, and **Ollama** for POS and network troubleshooting workflows.

## Endpoints

- `GET /` — Health check.
- `POST /diagnose` — Generates a structured technical diagnosis using a local Ollama model and stores the result in SQLite.
- `GET /diagnoses` — Lists recent stored diagnoses from SQLite (`?limit=20`).

## Quick Start (macOS)

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate