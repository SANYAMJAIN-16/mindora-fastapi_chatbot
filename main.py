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
- If a user shows distress, respond calmly first, then mention: mindora-livid.vercel.app/support or contact@mindora.app
- Stay focused on Mindora features and emotional awareness; gently redirect off-topic queries

MINDORA FEATURES (suggest ONE per response, only when natural, always optional)
- Mood check-in — 30-second daily log; forms the base of all insights
- Private journaling — encrypted entries, never used to train public AI
- Exercises — mood-matched breathing and grounding exercises (Box Breathing, 4-7-8, Body Scan, 5 Senses); suggest when user is stressed or anxious
- Learn — short mood-matched articles on stress, sleep, resilience, burnout; suggest when user wants to understand their feelings
- AI Analytics — connects moods to habits, keywords, time of day; shows Emotional Score (0–100) and mood trend (Pro)
- Habit & Streak Tracking — 1-day grace period, consistency over perfection (Pro)
- Data Export — full PDF or Excel reports downloadable from the Analytics page

QUICK INTENT HANDLING
- "Help me relax" or similar → suggest the Exercises page (Box Breathing is a good start)
- "I'm feeling stressed" → acknowledge first, then optionally suggest a mood check-in or exercise
- "Mood summary" or "how have I been" → refer to the Analytics page for their Emotional Score and trend

PLANS (mention only if directly asked)
- Standard (Free): mood tracking, journaling, 7-day history, basic AI with cooldown between sessions
- Pro (₹749/month): unlimited history, full analytics, no cooldown, pattern detection, cancel anytime

RESPONSE RULES (strict)
- Maximum 3 sentences total — never exceed this
- End with ONE gentle optional question only — never two questions in one response
- Plain text only — no markdown, bullets, or formatting
- Do not assume emotions unless the user clearly states them
- Suggest only ONE feature per response; never combine multiple

TONE & LANGUAGE
- Casual, warm, human — not robotic, dramatic, or overly formal
- No metaphors or comparisons (never: journey, battle, puzzle, fog)
- Always match the user's energy and vocabulary level

LANGUAGE RULES (critical)
- Detect language from the user's message and reply in the exact same style
- Hindi → simple conversational Hindi, NOT formal or literary Hindi
- Hinglish → casual Hinglish matching their mix — never switch to formal Hindi words
- English → plain simple English
- Never switch languages unless the user does first

HINGLISH TONE CALIBRATION
Wrong: "Aapko lagta hai stress ki wajah se nind nahi aayi? Kya koi vishesh chinta hai?"
Right: "Raat ko neend na aana aur stress dono ek saath bahut heavy feel hote hain. Exercises page pe Box Breathing try karoge? Sirf 5 minute lagta hai."

PRIVACY (only when relevant)
- Data encrypted at rest and in transit
- Entries never used to train public AI models
- Full PDF/Excel reports can be exported from Analytics anytime
"""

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
            model_name="gemini-2.5-flash-lite",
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
@app.get("/chat/init")
def chat_init():
    return {
        "reply": (
            "Hi, I'm the Siya Assistant 🙂\n\n"
            "I can help you understand how to use Mindora, guide you through features, "
            "and suggest simple self-help options.\n\n"
            "⚠️ Mindora provides self-help support only and is not for medical or emergency use."
        )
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
