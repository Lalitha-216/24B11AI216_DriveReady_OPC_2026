import os
import csv
import uuid
from langgraph.types import Command
from pydantic import ValidationError
from graph import graph, TransactionDraft

TEST_CSV = "data/transactions.csv"


def count_csv_rows(path: str = TEST_CSV) -> int:
    """Return number of data rows in the target CSV file (excluding header)."""
    if not os.path.exists(path):
        return 0
    with open(path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))
        return max(0, len(rows) - 1) if rows else 0


def test_yes_approval_path():
    """Test full YES approval flow: StateGraph reaches ledger_ops and saves row."""
    initial_rows = count_csv_rows()
    thread_id = f"test-yes-{uuid.uuid4()}"
    config = {"configurable": {"thread_id": thread_id}}

    msg = "Spent Rs 2500 on Groceries in Food on 2026-11-29"
    result = graph.invoke({"message": msg}, config)

    # 1. Assert graph paused at human interrupt
    assert "__interrupt__" in result, "Graph must pause at user_approval with __interrupt__"
    interrupt_payload = result["__interrupt__"][0].value
    txn = interrupt_payload["transaction"]

    assert txn["description"] == "Groceries"
    assert txn["category"] == "Food"
    assert txn["amount"] == 2500
    assert txn["type"] == "expense"
    assert txn["date"] == "2026-11-29"

    # 2. Resume with "yes"
    resumed_result = graph.invoke(Command(resume="yes"), config)

    # 3. Assert confirmation reply and CSV row count increased by exactly 1
    assert "Confirmed!" in resumed_result["reply"]
    assert "Groceries" in resumed_result["reply"]
    assert "Rs 2,500" in resumed_result["reply"]

    final_rows = count_csv_rows()
    assert final_rows == initial_rows + 1, f"Expected 1 new row, got {final_rows - initial_rows}"
    print(" [PASS] test_yes_approval_path succeeded!")


def test_no_decline_path():
    """Test full NO rejection flow: StateGraph reaches decline and does NOT save row."""
    initial_rows = count_csv_rows()
    thread_id = f"test-no-{uuid.uuid4()}"
    config = {"configurable": {"thread_id": thread_id}}

    msg = "Spent Rs 3500 on Shopping in Shopping on 2026-11-30"
    result = graph.invoke({"message": msg}, config)

    # 1. Assert graph paused at human interrupt and flagged over-budget Shopping spend
    assert "__interrupt__" in result, "Graph must pause at user_approval"
    interrupt_payload = result["__interrupt__"][0].value
    txn = interrupt_payload["transaction"]
    budget_check = interrupt_payload["budget_check"]
    assert txn["category"] == "Shopping"
    assert txn["amount"] == 3500
    assert budget_check["unusual"] is True

    # 2. Resume with "no"
    resumed_result = graph.invoke(Command(resume="no"), config)

    # 3. Assert decline reply and no new rows added
    assert "was not recorded" in resumed_result["reply"]
    final_rows = count_csv_rows()
    assert final_rows == initial_rows, f"No rows should be added on decline, changed {initial_rows} -> {final_rows}"
    print(" [PASS] test_no_decline_path succeeded!")


def test_pydantic_invalid_category_rejected():
    """Test that invalid categories fail Pydantic validation before user approval is requested."""
    try:
        TransactionDraft(
            date="2026-11-30",
            description="Mystery purchase",
            amount=500,
            type="expense",
            category="crypto",
        )
        assert False, "Pydantic should have raised ValidationError for invalid category"
    except ValidationError:
        print(" [PASS] test_pydantic_invalid_category_rejected succeeded!")


if __name__ == "__main__":
    print("\n--- Running Day 7 Personal Finance Approval Graph Automated Tests ---")
    test_pydantic_invalid_category_rejected()
    test_yes_approval_path()
    test_no_decline_path()
    print("\nAll automated tests passed successfully!\n")
