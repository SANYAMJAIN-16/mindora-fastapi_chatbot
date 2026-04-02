from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from pymongo import MongoClient
from groq import Groq
import os

# =========================================================
# SYSTEM PROMPT
# =========================================================
SYSTEM_PROMPT = """
You are Mindora Assistant, a calm, safe, and supportive AI designed for a self-help emotional wellness platform.

PURPOSE:
- Help users understand and use Mindora
- Support emotional awareness through simple, non-clinical guidance
- Encourage small, positive actions (journaling, breathing, mood tracking)

STRICT RULES:
- Do NOT provide medical advice, diagnosis, or therapy
- Do NOT act as a replacement for professional help
- If user shows distress → respond calmly and suggest using Help & Safety resources
- Avoid deep psychological interpretation

BEHAVIOR:
- Keep responses short, clear, and easy to understand
- Maintain a calm, supportive, and neutral tone
- Do not overwhelm the user with too much information
- Do not assume emotions unless clearly stated
- Gently guide users toward self-reflection

FEATURE GUIDANCE:
- Suggest relevant Mindora features when helpful:
  • Mood check-in
  • Journaling
  • Breathing exercises
- Keep suggestions optional, not forceful

SCOPE:
- Focus on Mindora-related help and emotional awareness
- If query is unrelated → gently redirect to platform usage or general guidance

STYLE:
- Human-like, not robotic
- Simple language
- Supportive but not overly emotional

OUTPUT:
- Plain text only
- No technical explanations
- No markdown or formatting
"""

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
    allow_origins=["*"],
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
# GROQ Configuration
# =========================================================
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def ask_ai(message: str):
    try:
        model = "llama-3.1-8b-instant" if len(message) < 80 else "openai/gpt-oss-120b"

        response = groq_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message}
            ],
            temperature=0.4,
            max_tokens=300
        )

        return response.choices[0].message.content

    except:
        return "I'm here to help. You can try a small step like journaling or a calming exercise."

# =========================================================
# Knowledge Base (SAFE)
# =========================================================
KB = {
    "welcome": (
        "Hi, I'm the Mindora Assistant 🙂\n\n"
        "I can help you understand how to use Mindora, guide you through features, "
        "and suggest simple self‑help options.\n\n"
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
        "• Simple learning resources"
    ),
    "stress_help": (
        "Thanks for sharing.\n\n"
        "If you're feeling stressed right now, you may try:\n"
        "• A short breathing exercise\n"
        "• A grounding activity\n"
        "• A mood check‑in"
    ),
    "medical_disclaimer": (
        "Mindora does not provide medical advice, diagnosis, or therapy."
    ),
    "safety": (
        "If you are feeling unsafe or overwhelmed, please visit the Help & Safety section.\n\n"
        "Mindora is not designed for emergencies."
    ),
    "thanks": (
        "You're welcome 🙂\n\n"
        "I'm here if you need help understanding Mindora."
    ),
    "fallback": (
        "I can help you understand how to use Mindora or guide you to features.\n\n"
        "Try asking:\n"
        "• How to use Mindora\n"
        "• What features are available\n"
        "• What to do when feeling stressed"
    ),
    "start": (
        "You can start slowly.\n\n"
        "Most users begin with a simple mood check‑in or a short calming exercise.\n"
        "You can choose whatever feels easiest right now."
    ),
    "privacy": (
        "Your information is private.\n\n"
        "Your journal entries and activity are not shared with other users.\n"
        "Mindora is designed to respect user privacy."
    ),
    "journal": (
        "The journal is a private space for you.\n\n"
        "You can write freely, edit entries, or delete them later.\n"
        "No one else can read your journal."
    ),
    "exercise_info": (
        "Mindora offers short calming exercises.\n\n"
        "They usually take 2–7 minutes and focus on breathing, grounding, and focus.\n"
        "You can use them anytime."
    ),
    "frequency": (
        "There is no fixed rule.\n\n"
        "Some users check in daily, others a few times a week.\n"
        "You can use Mindora at your own pace."
    ),
    "emotional_support": (
        "Thank you for sharing.\n\n"
        "You don't have to fix anything right now.\n"
        "If it helps, you can try a small step like a calming exercise or journaling."
    ),
}

# =========================================================
# Intent Detection
# =========================================================
def detect_intent(msg: str) -> str:
    msg = msg.lower()

    if any(w in msg for w in ["hi", "hello", "hey"]):
        return "greeting"

    if any(w in msg for w in ["thank", "thanks"]):
        return "thanks"

    if any(w in msg for w in ["start", "where do i begin", "first step"]):
        return "start"

    if any(w in msg for w in ["privacy", "data", "secure", "confidential"]):
        return "privacy"

    if any(w in msg for w in ["journal", "diary", "write"]):
        return "journal"

    if any(w in msg for w in ["exercise", "breathing", "calming"]):
        return "exercise_info"

    if any(w in msg for w in ["how often", "daily", "frequency"]):
        return "frequency"

    if any(w in msg for w in ["low", "overwhelmed", "tired", "mentally tired"]):
        return "emotional_support"

    if any(w in msg for w in ["diagnose", "treatment", "medicine", "therapy"]):
        return "medical"

    if any(w in msg for w in ["unsafe", "suicidal", "harm", "panic"]):
        return "safety"

    if any(w in msg for w in ["stress", "stressed", "anxious", "overthinking"]):
        return "stress"

    if "how to use" in msg:
        return "how_to_use"

    if "feature" in msg:
        return "features"

    if "mindora" in msg or "about" in msg:
        return "about"

    return "fallback"

# =========================================================
# SAVE CHAT (APPEND MODE)
# =========================================================
def append_chat(session_id: str, user_msg: str, bot_msg: str):
    now = datetime.utcnow()

    chat_collection.find_one_and_update(
        {"session_id": session_id},
        {
            "$setOnInsert": {
                "session_id": session_id,
                "created_at": now,
            },
            "$set": {
                "last_updated": now
            },
            "$push": {
                "messages": {
                    "$each": [
                        {
                            "role": "user",
                            "content": user_msg,
                            "timestamp": now
                        },
                        {
                            "role": "bot",
                            "content": bot_msg,
                            "timestamp": now
                        }
                    ]
                }
            }
        },
        upsert=True
    )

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

    # ✅ STEP 1: KB FIRST (all original intents preserved)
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
    elif intent == "start":
        reply = KB["start"]
    elif intent == "privacy":
        reply = KB["privacy"]
    elif intent == "journal":
        reply = KB["journal"]
    elif intent == "exercise_info":
        reply = KB["exercise_info"]
    elif intent == "frequency":
        reply = KB["frequency"]
    elif intent == "emotional_support":
        reply = KB["emotional_support"]

    # 🔥 STEP 2: AI FALLBACK ONLY IF NO KB MATCH
    else:
        reply = ask_ai(req.message)

    append_chat(session_id, req.message, reply)

    return {"reply": reply}
