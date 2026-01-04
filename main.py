from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import json
from datetime import datetime

# --------------------
# Models
# --------------------
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

# --------------------
# App
# --------------------
app = FastAPI()

# --------------------
# CORS (IMPORTANT)
# --------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # use specific domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------
# Constants
# --------------------
CHAT_LOG_FILE = "chat_logs.json"

KB = {
    "what_is_mindora": (
        "Mindora is a self-help and emotional wellness platform designed "
        "to help users manage stress and build calm habits."
    ),
    "medical_disclaimer": (
        "Mindora does not provide medical advice, diagnosis, or therapy."
    ),
    "stress_help": (
        "You may try a calming exercise or do a mood check-in from the dashboard."
    ),
    "safety": (
        "If you are feeling overwhelmed or unsafe, "
        "please use the Help & Safety section to access emergency resources. "
        "Mindora is not for emergency situations."
    )
}

WELCOME_MESSAGE = (
    "Hi, I’m the Mindora Assistant.\n\n"
    "I can help you understand Mindora, guide you through features, "
    "and suggest simple calming practices.\n\n"
    "⚠️ Mindora provides self-help support only and is not for medical or emergency use."
)

DEFAULT_REPLY = (
    "Thanks for reaching out. Your message has been noted. "
    "We will get in touch with you soon."
)

# --------------------
# Helpers
# --------------------
def save_chat(session_id: str, user_message: str, bot_reply: str):
    log_entry = {
        "session_id": session_id,
        "user_message": user_message,
        "bot_reply": bot_reply,
        "timestamp": datetime.utcnow().isoformat()
    }

    try:
        with open(CHAT_LOG_FILE, "r") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = []

    data.append(log_entry)

    with open(CHAT_LOG_FILE, "w") as f:
        json.dump(data, f, indent=2)

def detect_intent(msg: str):
    msg = msg.lower()
    if any(w in msg for w in ["diagnose", "treatment", "medicine", "therapy"]):
        return "medical"
    if any(w in msg for w in ["unsafe", "suicidal", "panic", "harm"]):
        return "safety"
    if any(w in msg for w in ["stress", "anxious", "overthinking", "pressure"]):
        return "stress"
    if "mindora" in msg or "about" in msg or "what is this" in msg:
        return "about"
    return "unknown"

# --------------------
# Routes
# --------------------
@app.get("/chat/init")
def chat_init():
    return {"reply": WELCOME_MESSAGE}

@app.post("/chat")
def chat(req: ChatRequest):
    session_id = req.session_id or "anonymous"
    intent = detect_intent(req.message)

    if intent == "medical":
        reply = KB["medical_disclaimer"]
    elif intent == "safety":
        reply = KB["safety"]
    elif intent == "stress":
        reply = KB["stress_help"]
    elif intent == "about":
        reply = KB["what_is_mindora"]
    else:
        reply = DEFAULT_REPLY

    # Save chat
    save_chat(session_id, req.message, reply)

    return {"reply": reply}
