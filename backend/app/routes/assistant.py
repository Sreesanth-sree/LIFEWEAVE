import math
import re
from datetime import timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import Task, Expense, Memory, User, utcnow
from app.auth.dependencies import get_current_user
from app.ai.intent import detect_intent
from app.ai.expense_categorizer import categorize
from app.ai.planner import build_schedule

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    language: str = "en"

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


T = {
    "en": {
        "task": "Task added: {t} (priority {p}).",
        "expense": "Added expense ₹{a} under {c}.",
        "memory": "I can remember this: \"{m}\". Approve it in the Memory tab.",
        "no_amt": "I couldn't find an amount. Try: spent 200 on lunch.",
        "plan": "Here is your plan for today:",
        "empty": "No pending tasks to schedule.",
        "chat": "I can add tasks, track expenses, plan your day, remember preferences and explain documents. What would you like to do?",
        "memory_found": "Here is what I remember about you:",
        "memory_empty": "I don't have any approved memories saved yet",
        "doc": "Open the Documents tab and upload a PDF or image to summarize it."
    },
    "te": {
        "task": "టాస్క్ జోడించబడింది: {t} (ప్రాధాన్యత {p}).",
        "expense": "₹{a} ఖర్చు {c} విభాగంలో చేర్చబడింది.",
        "memory": "ఇది గుర్తుంచుకోగలను: \"{m}\". Memory ట్యాబ్‌లో ఆమోదించండి.",
        "no_amt": "మొత్తం కనబడలేదు. ఉదా: 200 ఖర్చు భోజనం.",
        "plan": "ఈ రోజు మీ ప్రణాళిక:",
        "empty": "షెడ్యూల్ చేయడానికి టాస్క్‌లు లేవు.",
        "chat": "నేను టాస్క్‌లు జోడించగలను, ఖర్చులు లెక్కించగలను, రోజు ప్రణాళిక వేయగలను. ఏం చేయాలి?",
        "doc": "Documents ట్యాబ్‌లో PDF లేదా ఇమేజ్ అప్‌లోడ్ చేయండి.",
        "memory_found": "మీ గురించి నేను గుర్తుంచుకున్న విషయాలు:",
        "memory_empty": "మీ గురించి ఇంకా ఆమోదించిన జ్ఞాపకాలు ఏవీ లేవు."
    },
    "hi": {
        "task": "कार्य जोड़ा गया: {t} (प्राथमिकता {p}).",
        "expense": "₹{a} का खर्च {c} श्रेणी में जोड़ा गया।",
        "memory": "मैं यह याद रख सकता हूँ: \"{m}\"। Memory टैब में स्वीकृत करें।",
        "no_amt": "राशि नहीं मिली। उदाहरण: 200 खर्च खाना।",
        "plan": "आज की आपकी योजना:",
        "empty": "शेड्यूल करने के लिए कोई कार्य नहीं।",
        "chat": "मैं कार्य जोड़ सकता हूँ, खर्च ट्रैक कर सकता हूँ और दिन की योजना बना सकता हूँ। क्या करें?",
        "doc": "Documents टैब में PDF या इमेज अपलोड करें।",
        "memory_found": "मुझे आपके बारे में ये बातें याद हैं:",
        "memory_empty": "अभी तक आपकी कोई स्वीकृत यादें सेव नहीं हैं।"
    }
}

STRIP = r"^(add task|add a task|task|remind me to|remind me|remember that|remember|todo|to-do)\s*[:\-]?\s*"


@router.post("/chat")
def chat(
    body: ChatIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    lang = body.language if body.language in T else "en"
    tx = T[lang]
    msg = body.message.strip()
    intent = detect_intent(msg)
    if intent == "memory_retrieve":
        mems = db.query(Memory).filter(
            Memory.user_id == user.id,
            Memory.approved == True
        ).order_by(Memory.id.desc()).limit(10).all()

        if not mems:
            return {
                "intent": intent,
                "reply": tx["memory_empty"]
            }

        lines = [
            f"{index}. {memory.content}"
            for index, memory in enumerate(mems, start=1)
        ]

        return {
            "intent": intent,
            "reply": tx["memory_found"] + "\n" + "\n".join(lines),
            "data": [
                {"id": memory.id, "content": memory.content}
                for memory in mems
            ]
        }

    if intent == "expense":
        m = re.search(r"(\d+(?:\.\d+)?)", msg)

        if not m:
            return {"intent": intent, "reply": tx["no_amt"]}

        amount = float(m.group(1))
        if not math.isfinite(amount) or amount <= 0:
            return {"intent": intent, "reply": tx["no_amt"]}

        cat = categorize(msg)

        db.add(Expense(
            user_id=user.id,
            title=msg[:300],
            amount=amount,
            category=cat
        ))
        db.commit()

        return {
            "intent": intent,
            "reply": tx["expense"].format(a=f"{amount:g}", c=cat)
        }

    if intent == "task":
        low = msg.lower()
        now = utcnow()
        deadline = None

        if any(w in low for w in ["tomorrow", "రేపు", "कल"]):
            deadline = (now + timedelta(days=1)).replace(
                hour=18, minute=0, second=0, microsecond=0
            )
        elif any(w in low for w in ["today", "ఈ రోజు", "आज"]):
            deadline = now.replace(
                hour=20, minute=0, second=0, microsecond=0
            )

        prio = 3 if any(w in low for w in [
            "urgent", "important", "asap", "అత్యవసరం", "जरूरी"
        ]) else 2

        title = (re.sub(STRIP, "", msg, flags=re.I) or msg)[:300]

        db.add(Task(
            user_id=user.id,
            title=title,
            deadline=deadline,
            priority=prio
        ))
        db.commit()

        return {
            "intent": intent,
            "reply": tx["task"].format(t=title, p=prio)
        }

    if intent == "memory":
        content = (re.sub(STRIP, "", msg, flags=re.I) or msg)[:5000]

        db.add(Memory(
            user_id=user.id,
            content=content,
            approved=False
        ))
        db.commit()

        return {
            "intent": intent,
            "reply": tx["memory"].format(m=content)
        }

    if intent == "schedule":
        tasks = db.query(Task).filter(
            Task.user_id == user.id
        ).all()

        plan = build_schedule(tasks)

        if not plan["schedule"]:
            return {"intent": intent, "reply": tx["empty"]}

        lines = [
            f'{s["start"]}–{s["end"]}  {s["title"]}'
            for s in plan["schedule"]
        ]

        return {
            "intent": intent,
            "reply": tx["plan"] + "\n" + "\n".join(lines),
            "data": plan
        }

    if intent == "document":
        return {"intent": intent, "reply": tx["doc"]}

    mems = db.query(Memory).filter(
        Memory.user_id == user.id,
        Memory.approved == True
    ).limit(5).all()

    reply = tx["chat"]

    if mems:
        reply += "\n(" + "; ".join(m.content for m in mems) + ")"

    return {"intent": "chat", "reply": reply}