import uuid
from langgraph.types import Command
from graph import graph


def run_app():
    print("=" * 65)
    print("  Personal Finance Monitoring Agent - Approval & Ledger CLI")
    print("=" * 65)
    print("Enter a transaction (e.g. 'Spent Rs 2500 on Groceries in Food on 2026-11-29').")
    print("Type 'quit' or 'exit' to stop.\n")

    while True:
        try:
            msg = input("\nUser (or 'quit'): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting session.")
            break

        if not msg:
            continue
        if msg.lower() in ("quit", "exit"):
            print("Session ended.")
            break

        # Generate a distinct thread_id per transaction flow
        thread_id = str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}

        try:
            result = graph.invoke({"message": msg}, config)

            # Check if execution paused at the human-in-the-loop approval node
            if "__interrupt__" in result:
                interrupt_val = result["__interrupt__"][0].value
                txn = interrupt_val.get("transaction", {})
                budget_info = interrupt_val.get("budget_check", {})

                print("\n" + "-" * 50)
                print(" [TRANSACTION APPROVAL REQUEST]")
                print(f" Date        : {txn.get('date')}")
                print(f" Description : {txn.get('description')}")
                print(f" Type        : {txn.get('type')}")
                print(f" Category    : {txn.get('category')}")
                print(f" Amount      : Rs {txn.get('amount', 0):,.0f}")
                if txn.get("notes"):
                    print(f" Notes       : {txn.get('notes')}")
                print(f" Budget Check: {budget_info.get('alert', 'N/A')}")
                print("-" * 50)

                answer = input("USER: Approve and save this transaction? (yes / no): ").strip()
                result = graph.invoke(Command(resume=answer), config)

            print("\nBot:", result.get("reply", "No reply generated."))

        except Exception as e:
            print("\nBot: Sorry, I couldn't parse that transaction. Please include amount, description, and category.")
            print(f"     (Validation note: {e})")


if __name__ == "__main__":
    run_app()
