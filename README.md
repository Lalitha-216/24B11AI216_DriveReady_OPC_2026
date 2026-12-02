# Agentic AI — Day 7: VS Code, Hand-offs, and Human Approval (Human-in-the-Loop)

Welcome to **Day 7** of the Agentic AI curriculum. Today's project transitions our **Personal Finance Monitoring Agent** out of Google Colab notebooks into a modular, standalone local Python project built with **VS Code**, **LangGraph**, **Pydantic**, and virtual environments.

The workflow splits responsibilities between **Transaction Intake & Budget Assessment** and **Ledger Persistence**, separated by an explicit **Human Approval** gate (`interrupt()`).

---

## 1. From Colab to VS Code: Project Setup

### Project Layout
```
Day-7/
├── .env                # Secret API keys (IGNORED by Git, never committed)
├── .env.example        # Sanitized template for environment configuration
├── .gitignore          # Excludes .env, .venv/, __pycache__/, and data/*.csv
├── requirements.txt    # Dependencies (langchain, langchain-groq, langgraph, pydantic, etc.)
├── tools.py            # Category budgets, historical averages, read-only budget check, CSV persistence, fallback extractor
├── graph.py            # LangGraph StateGraph, nodes, edges, InMemorySaver checkpointer
├── app.py              # Interactive CLI with interrupt handling and resume command
├── test_graph.py       # Automated test suite for YES, NO, and Pydantic validation flows
├── break_it_test.py    # Controlled experiment demonstrating interrupt replay duplicate-write bug
└── README.md           # Day 7 documentation
```

---

## 2. Role Split: Intake vs. Ledger Operations

1. **Role 1 (`intake` — Transaction Parser & Budget Checker):**
   Parses the user's natural-language transaction into a validated `TransactionDraft` Pydantic model and performs a **read-only** budget and unusual-spending check (`assess_budget_impact()`) against `CATEGORY_BUDGETS` and `HISTORICAL_AVERAGES`.
2. **Role 2 (`ledger_ops` — Ledger Persistence):**
   Executes **only** after explicit user approval, calling `save_transaction()` to append the confirmed entry to `data/transactions.csv`.

---

## 3. The Hand-off: Pydantic State Schema (`graph.py`)

```python
class TransactionDraft(BaseModel):
    date: str
    description: str
    amount: float  # > 0, in INR (Rs)
    type: Literal["income", "expense"]
    category: Literal["Salary", "Food", "Transportation", "Shopping", "Utilities", "Entertainment", "Other"]
    notes: str = ""
```

---

## 4. Four-Node Approval Graph Architecture

```mermaid
flowchart LR
    START([START]) --> intake["intake<br>(Parse & Budget Check)"]
    intake --> approval["user_approval<br>(interrupt)"]
    approval -- "state['approved'] == True" --> ops["ledger_ops<br>(save_transaction)"]
    approval -- "state['approved'] == False" --> dec["decline<br>(no write)"]
    ops --> END_NODE([END])
    dec --> END_NODE
```

---

## 5. Running & Testing

### Install dependencies in a virtual environment
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Configure credentials
Copy `.env.example` to `.env` and add your Groq key:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
```
*(If no real key is configured, `tools.py` automatically uses `FallbackStructuredExtractor` so tests and CLI flows still run locally.)*

### Run automated tests
```powershell
python test_graph.py
```

### Run the Break-It-On-Purpose experiment
```powershell
python break_it_test.py
```
Demonstrates why putting `save_transaction()` before `interrupt()` causes a premature write (1 row before approval) and a duplicate write on `Command(resume="yes")` (2 rows after a single approval) due to LangGraph node replay.

### Launch interactive CLI
```powershell
python app.py
```
