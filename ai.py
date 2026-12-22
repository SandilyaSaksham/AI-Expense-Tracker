"""AI layer. Uses Claude if ANTHROPIC_API_KEY is set, otherwise a free local
rule-based engine (no key, no internet, no cost)."""
import os, json, re
from datetime import date, timedelta

CATEGORIES = ["Food", "Travel", "Shopping", "Bills", "Rent", "Health",
              "Entertainment", "Education", "Groceries", "Other"]
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")

KEYWORDS = {
    "Food": ["chai", "tea", "coffee", "samosa", "pizza", "burger", "lunch", "dinner",
             "breakfast", "zomato", "swiggy", "restaurant", "biryani", "snacks", "khana", "maggi"],
    "Travel": ["uber", "ola", "rapido", "bus", "metro", "train", "petrol", "diesel",
               "auto", "cab", "flight", "ticket", "fuel", "toll"],
    "Shopping": ["amazon", "flipkart", "myntra", "shirt", "shoes", "jeans", "dress", "kapde", "mobile", "headphone"],
    "Bills": ["bill", "recharge", "electricity", "bijli", "wifi", "internet", "gas", "water", "emi", "insurance"],
    "Rent": ["rent", "kiraya", "pg", "hostel", "maintenance"],
    "Health": ["doctor", "medicine", "dawai", "hospital", "pharmacy", "gym", "clinic", "test"],
    "Entertainment": ["movie", "netflix", "spotify", "game", "party", "concert", "hotstar", "prime"],
    "Education": ["book", "course", "udemy", "fees", "fee", "tuition", "exam", "coaching", "kitab"],
    "Groceries": ["sabzi", "vegetables", "grocery", "kirana", "milk", "doodh", "fruits", "atta", "dal", "bigbasket", "blinkit"],
}


def _api_key():
    try:
        import streamlit as st
        if "ANTHROPIC_API_KEY" in st.secrets:
            return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        pass
    return os.getenv("ANTHROPIC_API_KEY")


def ai_enabled() -> bool:
    return bool(_api_key())


# ---------- Local (free) engine ----------
def _guess_category(text: str) -> str:
    words = re.findall(r"[a-z]+", text.lower())
    for cat, keys in KEYWORDS.items():
        if any(k in words for k in keys):
            return cat
    return "Other"


def _local_parse(sentence: str, today: str) -> dict | None:
    m = re.search(r"(\d+(?:\.\d+)?)", sentence.replace(",", ""))
    if not m:
        return None
    amount = float(m.group(1))
    d = date.fromisoformat(today)
    low = sentence.lower()
    if "parso" in low:
        d -= timedelta(days=2)
    elif "kal" in low or "yesterday" in low:
        d -= timedelta(days=1)
    desc = re.sub(r"[\d.,₹]+|\b(rupay|rupaye|rupees|rs|inr|aaj|kal|parso|today|yesterday|ka|ke|ki|me|mein|par|ko|ne)\b",
                  " ", sentence, flags=re.I)
    desc = re.sub(r"\s+", " ", desc).strip() or sentence.strip()
    return {"amount": amount, "category": _guess_category(sentence),
            "description": desc, "date": d.isoformat()}


def _local_insights(summary: str) -> str:
    rows = re.findall(r"^\s*(\w+)\s+([\d.]+)\s+(\d+)\s*$", summary, flags=re.M)
    data = sorted(((c, float(t)) for c, t, _ in rows), key=lambda x: -x[1])
    if not data:
        return "Abhi analysis ke liye data kam hai."
    total = sum(t for _, t in data)
    lines = [f"**Summary:** Is mahine kul ₹{total:,.0f} kharch hua.", "", "**Top kharche:**"]
    for c, t in data[:3]:
        lines.append(f"- {c}: ₹{t:,.0f} ({t / total * 100:.0f}%)")
    tips = {
        "Food": "Bahar khana haftey me 2 baar tak rakho, ghar ka khana try karo.",
        "Shopping": "Kharidne se pehle 24 ghante ruko, impulse buying kam hogi.",
        "Travel": "Roz ke safar ke liye metro/bus pass ya carpool socho.",
        "Entertainment": "Subscriptions check karo, jo use nahi hote unhe band karo.",
        "Bills": "Unused plans/recharge downgrade karo.",
        "Groceries": "Haftey ka list bana ke ek baar me kharido.",
    }
    lines += ["", "**Saving tips:**"]
    n = 0
    for c, _ in data:
        if c in tips and n < 3:
            lines.append(f"- {tips[c]}"); n += 1
    if n == 0:
        lines.append("- Har mahine income ka kam se kam 20% pehle hi bachat me daalo.")
    return "\n".join(lines)


# ---------- Claude engine (optional) ----------
def _ask(system: str, user: str, max_tokens: int = 600) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=_api_key())
    msg = client.messages.create(model=MODEL, max_tokens=max_tokens, system=system,
                                 messages=[{"role": "user", "content": user}])
    return "".join(b.text for b in msg.content if b.type == "text").strip()


def parse_expense(sentence: str, today: str) -> dict | None:
    if not ai_enabled():
        return _local_parse(sentence, today)
    system = ("You extract an expense from a user's sentence (English/Hindi/Hinglish). "
              f"Today is {today}. Reply ONLY with JSON: "
              '{"amount": number, "category": one of ' + json.dumps(CATEGORIES) +
              ', "description": short string, "date": "YYYY-MM-DD"}. '
              "If no amount is found, reply {}.")
    try:
        raw = re.sub(r"^```(?:json)?|```$", "", _ask(system, sentence, 200).strip()).strip()
        data = json.loads(raw)
        return data if data.get("amount") else None
    except Exception:
        return _local_parse(sentence, today)


def get_insights(summary: str) -> str:
    if not ai_enabled():
        return _local_insights(summary)
    system = ("You are a friendly personal finance coach for an Indian user. Reply in simple "
              "Hinglish. Give: 1) short summary, 2) top 3 overspending areas, 3) 3 practical "
              "tips to save money. Amounts are in INR. Be concise.")
    try:
        return _ask(system, summary, 700)
    except Exception:
        return _local_insights(summary)
