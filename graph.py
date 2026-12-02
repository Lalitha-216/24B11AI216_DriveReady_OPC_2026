from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from tools import llm, assess_budget_impact, save_transaction, FallbackStructuredExtractor


# -------------------------------------------------------------
# 1. Pydantic Hand-off Schema
# -------------------------------------------------------------
class TransactionDraft(BaseModel):
    """A personal finance transaction parsed from a user's message."""
    date: str = Field(description="Transaction date in YYYY-MM-DD format or as stated by the user")
    description: str = Field(description="Short description of the transaction, e.g. Groceries, Bus pass", min_length=1)
    amount: float = Field(description="Amount in Indian Rupees (Rs), must be greater than 0", gt=0)
    type: Literal["income", "expense"] = Field(description="Transaction type: income or expense")
    category: Literal["Salary", "Food", "Transportation", "Shopping", "Utilities", "Entertainment", "Other"] = Field(
        description="Spending or income category"
    )
    notes: str = Field(default="", description="Optional notes")


# -------------------------------------------------------------
# 2. Graph State
# -------------------------------------------------------------
class FinanceState(TypedDict, total=False):
    message: str       # User's raw chat message
    transaction: dict  # Clean structured draft prepared by Intake
    budget_check: dict # Read-only budget & unusual-spending assessment
    approved: bool     # Decision recorded by the User Approval node
    reply: str         # Final message back to the user


# -------------------------------------------------------------
# 3. Structured Extractor Configuration
# -------------------------------------------------------------
if llm is not None:
    extractor = llm.with_structured_output(TransactionDraft)
else:
    extractor = FallbackStructuredExtractor(TransactionDraft)


# -------------------------------------------------------------
# 4. Graph Nodes
# -------------------------------------------------------------
def intake(state: FinanceState) -> dict:
    """Intake Node: Parses the user message into a validated transaction draft and checks budget impact."""
    txn_obj = extractor.invoke([
        ("system", "Extract a structured personal finance transaction from the user's message. Do not answer conversationally."),
        ("human", state["message"]),
    ])
    txn_dict = txn_obj.model_dump()
    budget_info = assess_budget_impact(txn_dict)

    return {
        "transaction": txn_dict,
        "budget_check": budget_info,
    }


def user_approval(state: FinanceState) -> dict:
    """Approval Node: Pauses execution and requests human confirmation before saving to the ledger."""
    txn_info = state.get("transaction", {})
    budget_info = state.get("budget_check", {})
    decision = interrupt({
        "question": "Approve and record this transaction?",
        "transaction": txn_info,
        "budget_check": budget_info,
    })
    is_approved = str(decision).strip().lower() in ("yes", "y", "approve", "approved", "true")
    return {"approved": is_approved}


def ledger_ops(state: FinanceState) -> dict:
    """Ledger Operations Node: Records approved transactions and returns confirmation."""
    t = state.get("transaction", {})
    save_transaction(t)
    budget_note = state.get("budget_check", {}).get("alert", "")
    return {
        "reply": (
            f"Confirmed! Recorded {t['type']} '{t['description']}' "
            f"(Rs {t['amount']:,.0f}, {t['category']}) on {t['date']}. {budget_note}"
        ).strip()
    }


def decline(state: FinanceState) -> dict:
    """Decline Node: Cancels without writing to the ledger when the user rejects."""
    t = state.get("transaction", {})
    desc = t.get("description", "this transaction")
    return {
        "reply": f"Cancelled: '{desc}' was not recorded. Your ledger remains unchanged."
    }


# -------------------------------------------------------------
# 5. Conditional Routing Logic
# -------------------------------------------------------------
def after_approval(state: FinanceState) -> str:
    """Route to ledger_ops on approval; route to decline on rejection."""
    return "ledger_ops" if state.get("approved", False) else "decline"


# -------------------------------------------------------------
# 6. Graph Assembly & Compilation
# -------------------------------------------------------------
builder = StateGraph(FinanceState)

builder.add_node("intake", intake)
builder.add_node("user_approval", user_approval)
builder.add_node("ledger_ops", ledger_ops)
builder.add_node("decline", decline)

builder.add_edge(START, "intake")
builder.add_edge("intake", "user_approval")
builder.add_conditional_edges(
    "user_approval",
    after_approval,
    {"ledger_ops": "ledger_ops", "decline": "decline"},
)
builder.add_edge("ledger_ops", END)
builder.add_edge("decline", END)

# Compile with InMemorySaver to persist state across interrupts
graph = builder.compile(checkpointer=InMemorySaver())
