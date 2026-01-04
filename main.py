from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from pymongo import MongoClient
import os

# =========================================================
# Request Model
# =========================================================
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

# =========================================================
# App Initialization
# =========================================================
app = FastAPI()

# =========================================================
# CORS CONFIGURATION
# =========================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # replace with frontend domain later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================================
# MongoDB Configuration
# =========================================================
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client["mindora"]
chat_collection = db["chats"]

# =========================================================
# Knowledge Base (SAFE, NON‑MEDICAL)
# =========================================================
KB = {
    "welcome": (
        "Hi, I’m the Mindora Assistant 🙂\n\n"
        "I can help you understand how to use Mindora, "
        "guide you through features, and suggest simple self‑help options.\n\n"
        "⚠️ Mindora provides self‑help support only and is not for medical or emergency use."
    ),

    "what_is_mindora": (
        "Mindora is a self‑help and emotional wellness platform.\n\n"
        "You can track your mood, try calming exercises, write private journals, "
        "and learn simple ways to manage everyday stress."
    ),

    "how_to_use": (
        "You can start by:\n"
        "• Checking in with your mood\n"
        "• Trying a short calming exercise\n"
        "• Writing in your private journal\n\n"
        "All features are available from the dashboard."
    ),

    "features": (
        "Mindora offers:\n"
        "• Mood & stress tracking\n"
        "• Short calming exercises\n"
        "• Private journaling\n"
        "• Simple learning resources\n\n"
        "You can explore these anytime from the dashboard."
    ),

    "stress_help": (
        "Thanks for sharing.\n\n"
        "If you’re feeling stressed right now, you may try:\n"
        "• A short breathing exercise\n"
        "• A grounding activity\n"
        "• A mood check‑in\n\n"
        "You can choose what feels right for you."
    ),

    "medical_disclaimer": (
        "Mindora does not provide medical advice, diagnosis, or therapy.\n\n"
        "For medical concerns, please consult a qualified professional."
    ),

    "safety": (
        "If you are feeling unsafe or overwhelmed, please visit the Help & Safety section.\n\n"
        "Mindora is not designed for emergencies."
    ),

    "thanks": (
        "You’re welcome 🙂\n\n"
        "I’m here if you need help understanding Mindora."
    ),

    "fallback": (
        "I can help you understand how to use Mindora or guide you to features.\n\n"
        "You can ask things like:\n"
        "• How to use Mindora\n"
        "• What features are available\n"
        "• What to do when feeling stressed"
    ),
}

# =========================================================
# Utility Functions
# =========================================================
def detect_intent(msg: str) -> str:
    msg = msg.lower()

    if any(w in msg for w in ["hi", "hello", "hey"]):
        return "greeting"

    if any(w in msg for w in ["thank", "thanks"]):
        return "thanks"

    if any(w in msg for w in ["diagnose", "treatment", "medicine", "therapy"]):
        return "medical"

    if any(w in msg for w in ["unsafe", "suicidal", "harm", "panic"]):
        return "safety"

    if any(w in msg for w in ["stress", "stressed", "anxious", "overthinking", "pressure"]):
        return "stress"

    if any(w in msg for w in ["how to use", "how do i use", "how does this work"]):
        return "how_to_use"

    if any(w in msg for w in ["features", "what can i do", "options"]):
        return "features"

    if any(w in msg for w in ["mindora", "about"]):
        return "about"

    return "fallback"


def save_chat(session_id: str, user_message: str, bot_reply: str):
    chat_collection.insert_one({
        "session_id": session_id,
        "user_message": user_message,
        "bot_reply": bot_reply,
        "timestamp": datetime.utcnow()
    })

# =========================================================
# Routes
# =========================================================
@app.get("/")
def root():
    return {
        "status": "ok",
        "message": "Mindora FastAPI chatbot is running",
        "docs": "/docs"
    }

@app.get("/chat/init")
def chat_init():
    return {"reply": KB["welcome"]}

@app.post("/chat")
def chat(req: ChatRequest):
    session_id = req.session_id or "anonymous"
    intent = detect_intent(req.message)

    if intent == "greeting":
        reply = KB["welcome"]
    elif intent == "about":
        reply = KB["what_is_mindora"]
    elif intent == "how_to_use":
        reply = KB["how_to_use"]
    elif intent == "features":
        reply = KB["features"]
    elif intent == "stress":
        reply = KB["stress_help"]
    elif intent == "medical":
        reply = KB["medical_disclaimer"]
    elif intent == "safety":
        reply = KB["safety"]
    elif intent == "thanks":
        reply = KB["thanks"]
    else:
        reply = KB["fallback"]

    save_chat(session_id, req.message, reply)
    return {"reply": reply}
