CATEGORIES = {
    "Food": ["food", "lunch", "dinner", "breakfast", "tea", "coffee", "snack", "restaurant", "biryani", "pizza", "grocery", "groceries", "భోజనం", "खाना"],
    "Travel": ["bus", "auto", "taxi", "cab", "uber", "ola", "train", "petrol", "fuel", "flight", "ticket", "ప్రయాణం", "यात्रा"],
    "Education": ["book", "course", "exam", "fee", "fees", "stationery", "printout", "pen", "చదువు", "पढ़ाई"],
    "Shopping": ["shirt", "shoes", "clothes", "amazon", "flipkart", "mall", "shopping"],
    "Bills": ["bill", "recharge", "electricity", "wifi", "internet", "rent", "mobile"],
    "Health": ["medicine", "doctor", "hospital", "pharmacy", "tablet"],
    "Entertainment": ["movie", "game", "netflix", "concert", "subscription"],
}


def categorize(text: str) -> str:
    t = text.lower()
    for cat, words in CATEGORIES.items():
        if any(w in t for w in words):
            return cat
    return "Other"
