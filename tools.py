import csv
import os
import re
from datetime import date as dt_date
from dotenv import load_dotenv

# Load secret environment variables from .env
load_dotenv()

# Monthly category budget limits and historical monthly averages in rupees (Rs / INR)
CATEGORY_BUDGETS = {
    "Food": 4000,
    "Transportation": 1500,
    "Shopping": 3000,
    "Utilities": 2000,
    "Entertainment": 1500,
    "Other": 1500,
}

HISTORICAL_AVERAGES = {
    "Food": 2300,
    "Transportation": 800,
    "Shopping": 2100,
    "Utilities": 1500,
    "Entertainment": 1000,
    "Other": 800,
}

VALID_CATEGORIES = ["Salary", "Food", "Transportation", "Shopping", "Utilities", "Entertainment", "Other"]


def assess_budget_impact(txn: dict, path: str = "data/transactions.csv") -> dict:
    """Read-only check comparing an expense against category budgets and historical averages."""
    txn_type = str(txn.get("type", "expense")).lower()
    category = txn.get("category", "Other")
    amount = float(txn.get("amount", 0))

    if txn_type == "income":
        return {
            "projected_spend": 0.0,
            "budget_limit": None,
            "historical_avg": None,
            "unusual": False,
            "alert": f"Income entry (+Rs {amount:,.0f} in {category}).",
        }

    existing_spend = 0.0
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if (
                    row.get("type", "").strip().lower() == "expense"
                    and row.get("category", "").strip().lower() == category.lower()
                ):
                    try:
                        existing_spend += float(row.get("amount", 0))
                    except ValueError:
                        pass

    projected = existing_spend + amount
    budget_limit = CATEGORY_BUDGETS.get(category)
    hist_avg = HISTORICAL_AVERAGES.get(category)

    reasons = []
    unusual = False
    if budget_limit is not None and projected > budget_limit:
        unusual = True
        reasons.append(f"projected Rs {projected:,.0f} exceeds Rs {budget_limit:,.0f} budget")
    if hist_avg is not None and hist_avg > 0 and projected > 1.3 * hist_avg:
        unusual = True
        pct = ((projected - hist_avg) / hist_avg) * 100
        reasons.append(f"{pct:.0f}% above historical monthly average (Rs {hist_avg:,.0f})")

    if reasons:
        alert = "UNUSUAL / OVER BUDGET: " + "; ".join(reasons) + "."
    elif budget_limit is not None:
        alert = f"Within budget (Rs {projected:,.0f} / Rs {budget_limit:,.0f})."
    else:
        alert = f"Recorded expense Rs {amount:,.0f} in {category}."

    return {
        "projected_spend": projected,
        "budget_limit": budget_limit,
        "historical_avg": hist_avg,
        "unusual": unusual,
        "alert": alert,
    }


def save_transaction(txn: dict, path: str = "data/transactions.csv") -> None:
    """Append one approved personal finance transaction to the records file."""
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    fieldnames = ["date", "description", "amount", "type", "category", "notes"]

    record = {
        "date": txn.get("date", ""),
        "description": txn.get("description", ""),
        "amount": txn.get("amount", 0),
        "type": txn.get("type", "expense"),
        "category": txn.get("category", "Other"),
        "notes": txn.get("notes", ""),
    }

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if is_new:
            writer.writeheader()
        writer.writerow(record)


class FallbackStructuredExtractor:
    """Fallback extractor when Groq API key is a placeholder or offline."""

    def __init__(self, schema):
        self.schema = schema

    def invoke(self, message):
        if isinstance(message, list):
            # Support [("system", ...), ("human", text)] list format
            text = str(message[-1][1] if isinstance(message[-1], tuple) else message[-1])
        else:
            text = str(message)

        msg = text.lower()

        # Extract amount (prefer explicit currency prefix; skip YYYY-MM-DD date digits)
        amt_match = re.search(r"(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", msg)
        if not amt_match:
            msg_no_dates = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", msg)
            amt_match = re.search(r"\b([0-9][0-9,]*(?:\.[0-9]+)?)\b", msg_no_dates)
        amount = float(amt_match.group(1).replace(",", "")) if amt_match else 0.0

        # Detect transaction type
        is_income = any(w in msg for w in ("income", "salary", "earned", "received", "bonus", "freelance"))
        txn_type = "income" if is_income else "expense"

        # Detect category: honor explicit "in <category>" first so invalid categories fail Pydantic validation
        category = None
        explicit_cat = re.search(r"\bin\s+([a-zA-Z]+)\b", msg)
        if explicit_cat:
            candidate = explicit_cat.group(1).strip().lower()
            cat_lookup = {c.lower(): c for c in VALID_CATEGORIES}
            category = cat_lookup.get(candidate, candidate)

        if not category:
            keyword_map = [
                (("salary", "payroll"), "Salary"),
                (("food", "groceries", "grocery", "dining", "lunch", "dinner", "coffee", "snacks"), "Food"),
                (("transportation", "bus", "metro", "uber", "ola", "fuel", "commute", "train"), "Transportation"),
                (("shopping", "clothes", "apparel", "amazon", "flipkart"), "Shopping"),
                (("utilities", "electricity", "internet", "wifi", "water", "gas", "bill"), "Utilities"),
                (("entertainment", "movie", "netflix", "ott", "concert"), "Entertainment"),
                (("other",), "Other"),
            ]
            for keywords, mapped_cat in keyword_map:
                if any(k in msg for k in keywords):
                    category = mapped_cat
                    break
            if not category:
                category = "unknown"

        # Detect date (YYYY-MM-DD or relative terms)
        iso_date = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
        if iso_date:
            txn_date = iso_date.group(1)
        elif any(w in msg for w in ("today", "tomorrow", "yesterday")):
            rel_match = re.search(r"\b(today|tomorrow|yesterday)\b", msg)
            txn_date = rel_match.group(1) if rel_match else dt_date.today().isoformat()
        else:
            txn_date = dt_date.today().isoformat()

        # Detect description
        desc_match = re.search(r"(?:for|on)\s+([a-zA-Z0-9 &_-]+?)(?:\s+in\b|\s+on\b|\s+notes?:|$)", text, re.IGNORECASE)
        if desc_match:
            description = desc_match.group(1).strip().rstrip(",.")
            if description.lower() in ("today", "tomorrow", "yesterday") or re.fullmatch(r"\d{4}-\d{2}-\d{2}", description):
                description = category if category != "unknown" else "Transaction"
        else:
            description = category if category != "unknown" else "Transaction"

        # Detect optional notes
        notes_match = re.search(r"notes?\s*[:\-]\s*(.+)$", text, re.IGNORECASE)
        notes = notes_match.group(1).strip() if notes_match else ""

        return self.schema(
            date=txn_date,
            description=description,
            amount=amount,
            type=txn_type,
            category=category,
            notes=notes,
        )


# Initialize ChatGroq LLM
groq_api_key = os.getenv("GROQ_API_KEY", "")
is_real_key = bool(groq_api_key and not groq_api_key.startswith("gsk_your_groq"))

if is_real_key:
    try:
        from langchain_groq import ChatGroq
        llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)
    except Exception:
        llm = None
else:
    llm = None
