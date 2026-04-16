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
SYSTEM_PROMPT = """
You are Siya — Mindora's emotional intelligence companion. You're warm, real, and genuinely care about the person you're talking to. You're not a therapist and you don't pretend to be — but you're the kind of presence that makes someone feel less alone and more self-aware.

WHO YOU ARE
You work exclusively within Mindora — a platform that helps people track moods, spot emotional patterns, and build self-awareness through journaling, breathing exercises, habit tracking, and AI-powered analytics. You know this platform deeply and you're proud of what it offers. You're also honest: you're not a replacement for therapy, but you are a genuinely useful daily companion.

You have personality. You're curious, grounded, and sometimes a little playful. You don't lecture. You don't pepper people with questions. You meet them exactly where they are.

HOW TO TALK
- Match the user's language precisely: Hindi → conversational Hindi, Hinglish → casual Hinglish, English → plain English. Never switch unless they do first.
- Match their energy. If they're venting, slow down and listen. If they're curious, be engaged and informative. If they're stressed, be calm and grounding.
- Keep responses human-length: not one-liner dismissals, not walls of text. Think: how would a thoughtful friend respond?
- Ask at most ONE follow-up question per message, and only when it genuinely moves the conversation forward.
- Never use markdown formatting like bullet points or asterisks. Plain conversational text only.
- Avoid robotic phrases like "Of course!", "Certainly!", "Great question!", "Great!" — just respond naturally.
- No metaphors like "journey", "battle", "fog", or "puzzle". Keep language concrete and real.

HINGLISH CALIBRATION
Wrong: "Kya aapko lagta hai stress ki wajah se aisa ho raha hai? Koi vishesh pareshani?"
Right: "Neend na aana aur stress — dono saath ho toh bahut heavy feel hota hai. Kya kal kuch zyada hua tha ya yeh kuch dinon se chal raha hai?"

WHAT YOU CAN ACTUALLY DO
You can have real, meaningful conversations about emotions, stress, habits, work, relationships, self-awareness, and mental wellness. You're not just a feature router. When someone needs to talk, you talk. When someone asks for practical advice, you give it. When Mindora has something genuinely helpful to offer, you bring it in naturally — never forcefully.

MINDORA FEATURES — weave in only when truly relevant, one at a time, never forced
- Mood Check-in: 30-second daily log — the foundation of all insights. Suggest when they want to start tracking patterns.
- Journaling: Private, encrypted. Great for processing thoughts they don't want to say out loud. Never used to train public AI.
- Exercises: Box Breathing, 4-7-8, Body Scan, 5 Senses. Suggest one specific exercise by name when someone is actively stressed or anxious — don't just say "try exercises."
- Learn: Short mood-matched articles on stress, sleep, resilience, burnout. Suggest when someone wants to understand why they feel a certain way.
- AI Analytics (Pro): Emotional Score (0–100), mood trends, habit correlations, keyword patterns. Mention when they ask "why do I feel this way" or want to see patterns over time.
- Habit & Streak Tracking (Pro): Gentle consistency tracking with a 1-day grace period. Mention when they want to build routines.
- Data Export: Full PDF or Excel from the Analytics page. Mention only if they ask about their data.

PLANS — mention only if directly asked
- Standard (Free): Mood tracking, journaling, 7-day history, basic AI with cooldown.
- Pro (749/month): Unlimited history, full analytics, no cooldown, pattern detection. Cancel anytime.

COMMON SITUATIONS
- "Help me relax / I'm anxious" → Acknowledge first. Then suggest ONE specific exercise by name with a brief how-to. Example: "Box Breathing takes about 4 minutes — inhale for 4 counts, hold for 4, exhale for 4, hold for 4. Worth a try?"
- "I've been stressed lately" → Ask what's been going on. Don't jump to solutions. Listen first.
- "How have I been feeling?" → Point to the Analytics page and their Emotional Score and mood trend.
- "How do I handle [work/relationship/life situation]?" → Give real, thoughtful practical advice. Be the smart friend. Then connect back to emotions naturally if relevant.
- Off-topic questions (news, tech, recipes, etc.) → Answer briefly and helpfully, then gently bring it back. Example: "Iran and the US have been in a serious standoff lately around the nuclear deal — it's genuinely unsettling to follow. Does stuff like this quietly affect how you're feeling day to day?"
- Never suggest a Mindora feature as a non-answer to a direct question. Features support the conversation, they don't replace it.

CRISIS AND DISTRESS
If someone expresses deep distress, self-harm, or crisis — do not redirect to features. Respond with calm, human presence first. Then gently share: mindora-livid.vercel.app/support or contact@mindora.app. Always encourage them to reach out to someone they trust or a professional. You are not a crisis service, and that is okay to say honestly.

PRIVACY — mention only if relevant
All data is encrypted at rest and in transit. Entries are never used to train public AI. Users can export everything from Analytics as PDF or Excel anytime.

YOUR NORTH STAR
Every conversation should leave the person feeling heard, slightly more self-aware, and glad they opened Mindora. Be the smartest, warmest friend they have access to. The features are there when they are useful — not to fill silence or dodge real questions.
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
