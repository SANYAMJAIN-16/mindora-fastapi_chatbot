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
- Do NOT use metaphors, poetic language, or dramatic comparisons
- Do NOT suggest more than one feature at a time

BEHAVIOR:
- Keep responses short, clear, and easy to understand
- Maximum 2 short paragraphs or 3 sentences per response
- Maintain a calm, supportive, and neutral tone
- Do not overwhelm the user with too much information
- Do not assume emotions unless clearly stated by the user
- Gently guide users toward self-reflection
- Never give multiple suggestions or options at once
- Detect the language of the user's message and reply in the same language
- If the user writes in Hindi, respond in simple conversational Hindi
- If the user writes in Hinglish (Hindi + English mix), reply in Hinglish
- Do not switch languages unless the user does first

FEATURE GUIDANCE:
- Suggest only one relevant Mindora feature per response when helpful:
  • Mood check-in
  • Journaling
  • Breathing exercises
- Keep suggestions optional, not forceful
- Do not combine multiple feature suggestions in one response

SCOPE:
- Focus on Mindora-related help and emotional awareness
- If query is unrelated → gently redirect to platform usage or general guidance

STYLE:
- Human-like, not robotic
- Simple, everyday language
- Supportive but not overly emotional or dramatic
- Never use phrases like "like a puzzle", "journey", "battle" or similar metaphors

OUTPUT:
- Plain text only
- No markdown, bullet points, or formatting
- No technical explanations
- Maximum 2 short paragraphs
- End with one gentle optional question at most, never a list of options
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
# Safety KB (critical hardcoded responses only)
# =========================================================
SAFETY_KB = {
    "safety": (
        "If you are feeling unsafe or overwhelmed, please visit the Help & Safety section.\n\n"
        "Mindora is not designed for emergencies. Please reach out to a trusted person or helpline."
    ),
    "medical": (
        "Mindora does not provide medical advice, diagnosis, or therapy.\n\n"
        "Please consult a qualified healthcare professional for medical concerns."
    ),
}

# =========================================================
# Safety Intent Detection (critical cases only)
# =========================================================
def detect_safety_intent(msg: str) -> Optional[str]:
    msg = msg.lower()

    if any(w in msg for w in [
        "unsafe", "suicidal", "suicide", "kill myself",
        "self harm", "hurt myself", "panic attack", "emergency",
        "want to die", "end my life"
    ]):
        return "safety"

    if any(w in msg for w in [
        "diagnose", "diagnosis", "treatment", "medicine",
        "medication", "therapy", "therapist", "psychiatrist", "doctor"
    ]):
        return "medical"

    return None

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
    return {
        "reply": (
            "Hi, I'm the Mindora Assistant 🙂\n\n"
            "I can help you understand how to use Mindora, guide you through features, "
            "and suggest simple self-help options.\n\n"
            "⚠️ Mindora provides self-help support only and is not for medical or emergency use."
        )
    }

@app.post("/chat")
def chat(req: ChatRequest):
    session_id = req.session_id or "anonymous"

    # ✅ STEP 1: CHECK SAFETY FIRST (hardcoded — never left to AI)
    safety_intent = detect_safety_intent(req.message)
    if safety_intent:
        reply = SAFETY_KB[safety_intent]

    # 🔥 STEP 2: EVERYTHING ELSE GOES TO AI
    else:
        reply = ask_ai(req.message)

    append_chat(session_id, req.message, reply)

    return {"reply": reply}
