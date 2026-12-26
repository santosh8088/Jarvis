from uuid import uuid4
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .agent import LocalAgent, OllamaUnavailable
from .config import get_settings
from .memory import ConversationStore

settings = get_settings()
store = ConversationStore(settings.jarvis_db_path)
agent = LocalAgent(settings)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = Field(default=None, max_length=80)

class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    model: str

app = FastAPI(title="JARVIS API", version="0.1.0",
              description="Local-first personal AI assistant API.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "service": "jarvis-api", "version": "0.1.0"}

@app.get("/api/v1/status")
async def status():
    available = await agent.is_available()
    return {"status": "ready" if available else "degraded",
            "inference": "ollama", "model": settings.ollama_model,
            "model_available": available}

@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid4())
    history = store.get_messages(conversation_id, limit=30)
    messages = [{"role": m["role"], "content": m["content"]} for m in history]
    messages.append({"role": "user", "content": request.message})
    try:
        reply = await agent.reply(messages)
    except OllamaUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    store.add_message(conversation_id, "user", request.message)
    store.add_message(conversation_id, "assistant", reply)
    return ChatResponse(conversation_id=conversation_id, reply=reply,
                        model=settings.ollama_model)

@app.get("/api/v1/conversations/{conversation_id}")
async def conversation(conversation_id: str):
    return {"conversation_id": conversation_id,
            "messages": store.get_messages(conversation_id)}
