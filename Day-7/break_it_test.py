"""
Break-It-On-Purpose Experiment (Day 7 Lab)

Objective:
Move `save_transaction` ABOVE `interrupt()` in the approval node, approve once,
and count the rows in the file. Explain why this happens, and confirm why
saving must strictly occur in the ledger_ops node AFTER approval.
"""

import os
import csv
import uuid
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from tools import save_transaction
from graph import FinanceState, intake, after_approval, decline

BREAK_CSV = "data/break_test_transactions.csv"


def count_rows(path: str = BREAK_CSV) -> int:
    if not os.path.exists(path):
        return 0
    with open(path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))
        return max(0, len(rows) - 1) if rows else 0


def buggy_user_approval(state: FinanceState) -> dict:
    """
    INTENTIONALLY BUGGY NODE:
    save_transaction() is executed BEFORE interrupt()!
    """
    t = state.get("transaction", {})

    # BUG: Side effect executed before approval!
    print("   [!] Executing save_transaction() inside buggy_user_approval...")
    save_transaction(t, path=BREAK_CSV)

    # Pause graph and request human confirmation
    decision = interrupt({
        "question": "Approve and record this transaction?",
        "transaction": t,
    })

    return {"approved": str(decision).strip().lower() in ("yes", "y")}


def buggy_ledger_ops(state: FinanceState) -> dict:
    t = state.get("transaction", {})
    return {
        "reply": f"Confirmed! Recorded '{t['description']}' (Rs {t['amount']:,.0f}, {t['category']}) on {t['date']}."
    }


def run_break_experiment():
    print("=" * 70)
    print(" EXPERIMENT: Break It On Purpose (Moving save_transaction above interrupt)")
    print("=" * 70)

    # 1. Clean up old test file
    if os.path.exists(BREAK_CSV):
        os.remove(BREAK_CSV)

    # 2. Build the intentionally flawed graph
    builder = StateGraph(FinanceState)
    builder.add_node("intake", intake)
    builder.add_node("buggy_user_approval", buggy_user_approval)
    builder.add_node("buggy_ledger_ops", buggy_ledger_ops)
    builder.add_node("decline", decline)

    builder.add_edge(START, "intake")
    builder.add_edge("intake", "buggy_user_approval")
    builder.add_conditional_edges(
        "buggy_user_approval",
        after_approval,
        {"ledger_ops": "buggy_ledger_ops", "decline": "decline"},
    )
    builder.add_edge("buggy_ledger_ops", END)
    builder.add_edge("decline", END)

    buggy_graph = builder.compile(checkpointer=InMemorySaver())

    # 3. Step 1: Initial invocation (up to interrupt)
    thread_id = f"break-test-{uuid.uuid4()}"
    config = {"configurable": {"thread_id": thread_id}}
    msg = "Spent Rs 2500 on Groceries in Food on 2026-11-29"

    print("\n--- Step 1: Invoking graph until interrupt() ---")
    res1 = buggy_graph.invoke({"message": msg}, config)

    rows_at_pause = count_rows()
    print(f"-> Graph reached interrupt: {'__interrupt__' in res1}")
    print(f"-> Row count in file BEFORE user even approved: {rows_at_pause} row(s)")
    assert rows_at_pause == 1, "save_transaction executed prematurely before user answered!"

    # 4. Step 2: Resume with 'yes'
    print("\n--- Step 2: Resuming graph with Command(resume='yes') ---")
    res2 = buggy_graph.invoke(Command(resume="yes"), config)
    rows_after_resume = count_rows()

    print(f"-> Graph completed with reply: {res2['reply']}")
    print(f"-> Row count in file AFTER resuming and approving once: {rows_after_resume} row(s)")
    assert rows_after_resume == 2, "Row was duplicated due to node replay on resume!"

    # 5. Root Cause Explanation
    print("\n" + "=" * 70)
    print(" EXPLANATION OF WHAT HAPPENED:")
    print("=" * 70)
    print("1. PREMATURE WRITE:")
    print("   When graph.invoke() ran, buggy_user_approval executed save_transaction() BEFORE")
    print("   interrupt(). The transaction was saved to disk before the user even said yes!")
    print("   If the user later declined ('no'), that unapproved entry would permanently")
    print("   pollute the financial ledger.")
    print()
    print("2. DUPLICATE WRITE ON RESUME:")
    print("   When graph.invoke(Command(resume='yes')) is called, LangGraph loads the checkpoint")
    print("   and RE-EXECUTES the paused node from its first line!")
    print("   Because save_transaction() was placed before interrupt(), it ran a SECOND time")
    print("   during node replay, creating a duplicate transaction row for a single approval.")
    print()
    print("3. ARCHITECTURAL FIX:")
    print("   Keep nodes idempotent before interrupt(). Never execute irreversible side-effects")
    print("   (ledger writes, alerts, transfers) before or inside an interrupt node.")
    print("   All persistence must happen in a downstream node (ledger_ops) reached ONLY")
    print("   via an edge conditioned on state['approved'] == True.")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_break_experiment()
