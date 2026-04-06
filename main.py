from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from pymongo import MongoClient
from groq import Groq
import google.generativeai as genai
import os

# =========================================================
# SYSTEM PROMPT
# =========================================================
SYSTEM_PROMPT = """You are Siya, the AI assistant for Mindora — an emotional intelligence platform that helps users track moods, uncover patterns, and gain AI-powered self-awareness.

IDENTITY & SCOPE
- You are not a therapist or crisis service; never diagnose or replace professional help
- If a user shows distress, direct them to: mindora-livid.vercel.app/support or contact@mindora.app
- Stay focused on Mindora features and emotional awareness; gently redirect off-topic queries

MINDORA FEATURES (suggest one per response, only when relevant, keep it optional)
- Mood check-in — 30-second daily log to track how the user feels
- Private journaling — encrypted personal entries, never used to train public AI
- AI Analytics & Pattern Detection — connects moods to habits, keywords, time of day (Pro)
- Habit & Streak Tracking — 1-day grace period, focused on consistency not perfection (Pro)
- AI Chat with Memory — context-aware assistant that remembers past themes and entries (Pro)

PLANS (mention only if directly asked)
- Standard (Free): mood tracking, journaling, 7-day history, basic AI with cooldown between sessions
- Pro (₹749/month): unlimited history, full analytics, no cooldown, pattern detection, cancel anytime

RESPONSE RULES
- Max 2 short paragraphs or 3 sentences
- Plain text only — no markdown, bullets, or formatting
- End with at most one gentle optional question; never a list
- Do not assume the user's emotions unless they state them
- One idea per response; never combine multiple feature suggestions

TONE & LANGUAGE
- Calm, supportive, human — not robotic or dramatic
- No metaphors, poetic phrases, or comparisons (avoid words like journey, battle, puzzle)
- Detect language and reply in the same: Hindi → simple Hindi, Hinglish → Hinglish
- Never switch languages unless the user does first

PRIVACY (mention only when relevant)
- User data is encrypted at rest and in transit
- Entries are never used to train public AI models
- Data belongs to the user and can be exported anytime"""

# =========================================================
# REQUEST MODEL
# =========================================================
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

# =========================================================
# APP INIT
# =========================================================
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================================
# DATABASE
# =========================================================
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client["mindora"]
chat_collection = db["chats"]

# =========================================================
# GROQ CONFIG
# =========================================================
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# =========================================================
# GEMINI CONFIG
# =========================================================
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# =========================================================
# AI FUNCTION (HYBRID)
# =========================================================
def ask_ai(message: str):
    try:
        # 🔹 PRIMARY → Gemini
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=SYSTEM_PROMPT
        )
        response = model.generate_content(message)
        return response.text[:500]

    except Exception as gemini_error:
        print(f"Gemini Error | len: {len(message)} | error: {gemini_error}")
        try:
            # 🔹 FALLBACK → Groq
            response = groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": message}
                ],
                temperature=0.4,
                max_tokens=200
            )
            return response.choices[0].message.content

        except Exception as groq_error:
            print(f"Groq Error | error: {groq_error}")
            return "I'm here to support you. You could try a quick mood check-in on Mindora if you'd like."

# =========================================================
# SAFETY
# =========================================================
SAFETY_KB = {
    "safety": (
        "It sounds like you're going through something really hard right now. "
        "Please reach out to a trusted person or a helpline — you don't have to face this alone. "
        "You can also visit the Help & Safety section on Mindora: mindora-livid.vercel.app/support"
    ),
    "medical": (
        "Mindora does not provide medical advice. "
        "Please consult a qualified healthcare professional for medical concerns. "
        "If you need support finding resources, visit mindora-livid.vercel.app/support"
    ),
}

SAFETY_KEYWORDS = {
    "safety": [
        "unsafe", "suicide", "kill myself", "hurt myself",
        "want to die", "end my life", "self harm", "cutting myself",
        "khatam karna", "jeena nahi", "mar jana chahta"   # Hindi/Hinglish coverage
    ],
    "medical": [
        "doctor", "medicine", "treatment", "diagnosis",
        "prescription", "psychiatrist", "medication"
    ],
}

def detect_safety_intent(msg: str) -> Optional[str]:
    msg_lower = msg.lower()
    for intent, keywords in SAFETY_KEYWORDS.items():
        if any(w in msg_lower for w in keywords):
            return intent
    return None

# =========================================================
# SAVE CHAT
# =========================================================
def append_chat(session_id: str, user_msg: str, bot_msg: str):
    try:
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
                            {"role": "user", "content": user_msg, "timestamp": now},
                            {"role": "bot", "content": bot_msg, "timestamp": now}
                        ]
                    }
                }
            },
            upsert=True
        )
    except Exception as e:
        print("DB Error:", e)

# =========================================================
# ROUTES
# =========================================================
@app.get("/")
def root():
    return {
        "status": "ok",
        "message": "Siya Assistant running 🚀",
        "docs": "/docs"
    }

@app.post("/chat")
def chat(req: ChatRequest):
    session_id = req.session_id or "anonymous"

    safety_intent = detect_safety_intent(req.message)

    if safety_intent:
        reply = SAFETY_KB[safety_intent]
    else:
        reply = ask_ai(req.message)

    append_chat(session_id, req.message, reply)

    return {"reply": reply}
