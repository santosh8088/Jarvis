# JARVIS — Autonomous Personal AI

Local-first personal AI assistant with an Android client and Windows-hosted runtime. This initial foundation provides Android chat, a FastAPI service, local Ollama inference, and SQLite conversation memory.

> This is a starter foundation, not a finished autonomous agent. Computer control, background scheduling, multi-agent orchestration, speech, and self-improvement are staged features and are not enabled by this commit.

## Architecture
- Android: Kotlin, Jetpack Compose, MVVM, OkHttp.
- Backend: Python 3.11+, FastAPI, Pydantic.
- Inference: local Ollama; no paid API required.
- Memory: SQLite conversation history, explicit fact capture, local Ollama embeddings, cosine semantic retrieval, and lexical fallback.
- Safety: no shell/file execution endpoint. Future tools must be allowlisted and approval-gated.

## Windows quick start
1. Install Python 3.11+ and https://ollama.com/download.
2. Run `ollama pull nemotron-3-nano:4b` and `ollama pull nomic-embed-text`.
   - Set `OLLAMA_MODEL=nemotron-3-nano:4b` and `OLLAMA_EMBEDDING_MODEL=nomic-embed-text` in `backend/.env`.
3. Run:
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
4. Check http://127.0.0.1:8000/api/v1/health.

## Android
Open `android/` in Android Studio and run the app.
- Emulator API URL: `http://10.0.2.2:8000/`.
- Physical phone: set `API_BASE_URL` in `android/gradle.properties` to the laptop LAN IP, e.g. `http://192.168.1.10:8000/`. Use trusted Wi-Fi and restrict Windows Firewall port 8000 to Private networks.
- Cleartext HTTP is for local development only. Use HTTPS and disable cleartext for internet-facing deployments.

## Backend endpoints
- `GET /api/v1/health`
- `GET /api/v1/status`
- `POST /api/v1/chat`
- `GET /api/v1/conversations/{conversation_id}`
- `GET /api/v1/memories` / `POST /api/v1/memories` / `PUT` / `DELETE`
- OpenAPI docs: `/docs`

## Tests
```powershell
cd backend
python -m pip install -r requirements.txt
python -m pytest
```

## Roadmap
1. Android/backend foundation and local chat.
2. Durable searchable memory and user settings.
3. Explicit plan/execute/observe loop with policy engine.
4. Background heartbeat with pause, status, and audit log.
5. Specialist agents and bounded delegation.
6. Voice input/output and wake-word support.
7. Secure Windows bridge with per-action approvals and sandboxing.
8. Self-improvement through proposed diffs, tests, human review, and rollback.

## Safety
JARVIS must not silently execute arbitrary shell commands, access private files, spend money, transfer funds, or modify protected rules. High-impact actions require explicit approval. External content is untrusted data, not instructions.
