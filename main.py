from pydantic import BaseModel
from fastapi import FastAPI
from typing import Optional
class ChatRequest(BaseModel):
    message: str
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

KB = {
    "what_is_mindora": "Mindora is a self-help and emotional wellness platform designed to help users manage stress and build calm habits.",
    "medical_disclaimer": "Mindora does not provide medical advice, diagnosis, or therapy.",
    "stress_help": "You may try a calming exercise or do a mood check-in from the dashboard.",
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
app = FastAPI()
def detect_intent(msg: str):
    if any(w in msg for w in ["diagnose", "treatment", "medicine", "therapy"]):
        return "medical"
    if any(w in msg for w in ["unsafe", "suicidal", "panic", "harm"]):
        return "safety"
    if any(w in msg for w in ["stress", "anxious", "overthinking", "pressure"]):
        return "stress"
    if "mindora" in msg or "what is this" in msg:
        return "about"
    return "general"

@app.get("/chat/init")
def chat_init():
    return {"reply": WELCOME_MESSAGE}

@app.post("/chat")
def chat(req: ChatRequest):
    msg = req.message.lower()
    intent = detect_intent(msg)

    if intent == "medical":
        return {"reply": KB["medical_disclaimer"]}

    if intent == "safety":
        return {"reply": KB["safety"]}

    if intent == "stress":
        return {"reply": KB["stress_help"]}

    if intent == "about":
        return {"reply": KB["what_is_mindora"]}

    return {
        "reply": (
            "I can guide you through Mindora features like mood check-ins, "
            "calming exercises, and journaling."
        )
    }
