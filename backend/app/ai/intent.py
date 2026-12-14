"""Intent recognition for English / Telugu / Hindi."""

from app.config import USE_TRANSFORMER

KEYWORDS = {
    "memory_retrieve": [
        "what do you remember",
        "what do you know about me",
        "show my memories",
        "show saved memories",
        "my saved memory",
        "my saved preference",
        "what is my preference",
        "recall my memory",
        "నా గురించి నీకు ఏమి తెలుసు",
        "నేను చెప్పిన విషయాలు",
        "मेरे बारे में क्या जानते हो",
        "मेरी यादें दिखाओ",
    ],

    "memory": [
        "remember that",
        "remember this",
        "remember",
        "my preference",
        "i prefer",
        "గుర్తుంచుకో",
        "గుర్తు పెట్టుకో",
        "याद रखो",
        "याद रखें",
    ],

    "schedule": [
        "schedule",
        "plan my day",
        "my day",
        "షెడ్యూల్",
        "రోజు ప్రణాళిక",
        "शेड्यूल",
        "दिन की योजना",
    ],

    "expense": [
        "spent",
        "expense",
        "paid",
        "bought",
        "ఖర్చు",
        "చెల్లించా",
        "खर्च",
        "भुगतान",
    ],

    "task": [
        "remind",
        "task",
        "todo",
        "to-do",
        "deadline",
        "submit",
        "పని",
        "గుర్తు చేయి",
        "काम",
        "याद दिलाओ",
    ],

    "document": [
        "summarize",
        "summarise",
        "pdf",
        "document",
        "సారాంశం",
        "सारांश",
    ],
}

LABELS = list(KEYWORDS.keys()) + ["chat"]
_zero_shot = None


def _rules(text: str) -> str:
    t = text.lower().strip()

    # Check retrieval before memory saving.
    for word in KEYWORDS["memory_retrieve"]:
        if word in t:
            return "memory_retrieve"

    for intent, words in KEYWORDS.items():
        if intent == "memory_retrieve":
            continue

        if any(word in t for word in words):
            return intent

    return "chat"


def _transformer(text: str) -> str:
    global _zero_shot

    from transformers import pipeline

    if _zero_shot is None:
        _zero_shot = pipeline(
            "zero-shot-classification",
            model="joeddav/xlm-roberta-large-xnli"
        )

    candidates = [
        "retrieve saved personal memories",
        "remember something new",
        "daily schedule",
        "expense",
        "task or reminder",
        "document help",
        "general chat",
    ]

    out = _zero_shot(text, candidates)

    mapping = [
        "memory_retrieve",
        "memory",
        "schedule",
        "expense",
        "task",
        "document",
        "chat",
    ]

    return mapping[candidates.index(out["labels"][0])]


def detect_intent(text: str) -> str:
    rule = _rules(text)

    if rule != "chat" or not USE_TRANSFORMER:
        return rule

    try:
        return _transformer(text)
    except Exception:
        return rule