# Personal Finance Monitoring Agent

An AI-powered Personal Finance Monitoring Assistant that helps users track income and expenses, monitor budgets, identify unusual spending patterns, and receive personalized budgeting suggestions through natural language conversations.

Built as a six-day Agentic AI workshop project using Python, Groq LLMs, LangChain, Google Sheets, ChromaDB, and LangGraph.

## Project Overview

Managing personal finances requires more than recording transactions. Users need to understand their spending habits, identify unnecessary expenses, stay within budgets, and make better financial decisions.

The Personal Finance Monitoring Agent addresses this by combining Large Language Models (LLMs), tool-based agents, financial data processing, retrieval-augmented generation (RAG), and intent-based workflow orchestration.

Users can interact with the assistant using natural language instead of manually calculating their expenses.

## Key Features

### 1. AI-Powered Finance Assistant
- Conversational interaction using Groq LLMs.
- Answers personal finance and budgeting questions.
- Uses system prompts to maintain financial accuracy.
- Includes basic prompt-injection protection.

### 2. Transaction Management
- Add income and expense transactions.
- Categorize transactions automatically through agent-assisted tool selection.
- Store transactions in Google Sheets.
- Retrieve transactions by category, type, and month.
- Validate transaction details using Pydantic.
- Detect and prevent duplicate transaction entries.

### 3. Financial Analysis
- Calculate total monthly income.
- Calculate total monthly expenses.
- Determine remaining account balance from recorded transactions.
- Generate category-wise expense breakdowns.
- Calculate savings rate.
- Identify the highest spending category.

### 4. Budget Monitoring and Unusual Spending Detection
- Compare actual expenses against predefined monthly budgets.
- Identify budget overruns.
- Compare current spending against historical category averages.
- Flag spending that exceeds the historical average by more than 30%.
- Generate actionable budget adjustment suggestions.

### 5. RAG-Based Financial Knowledge
- Uses ChromaDB as a vector database.
- Stores general personal finance knowledge.
- Retrieves relevant information based on user queries.
- Provides guidance on:
  - 50/30/20 budgeting rule.
  - Emergency funds.
  - Needs versus wants.
  - Monthly budget planning.
  - Savings habits.
  - Recurring subscriptions.
  - Overspending management.
  - Debt and credit discipline.

### 6. Conversational Memory
- Uses LangGraph's InMemorySaver for conversation checkpointing.
- Maintains conversation context using thread IDs.
- Supports separate conversation threads for different users.
- Combines conversational memory with transaction tools and financial knowledge retrieval.

### 7. Intent Classification and Agentic Workflow

Classifies user messages into four categories:

| Intent | Function |
|---|---|
| Transaction | Add or retrieve transactions |
| Analysis | Analyze spending and budgets |
| Knowledge | Answer general finance questions |
| Other | Handle greetings and unrelated queries |

Based on the classified intent, LangGraph routes the request to the appropriate specialized agent.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Groq API | LLM inference |
| GPT-OSS models | Language model powering the assistant |
| LangChain | Agent development and tool integration |
| LangGraph | Workflow orchestration and conditional routing |
| Google Sheets | Transaction ledger and storage |
| gspread | Google Sheets integration |
| ChromaDB | Vector database |
| RAG | Financial knowledge retrieval |
| Pydantic | Transaction validation and structured outputs |
| OpenAI Python SDK | Groq API access through compatible interface |
| Google Colab | Development and execution environment |

## System Architecture

```mermaid
flowchart TD
    A["User Query"] --> B["LLM Intent Classifier"]
    B --> C{"Intent Classification"}

    C -->|Transaction| D["Transaction Agent"]
    C -->|Analysis| E["Financial Analysis Agent"]
    C -->|Knowledge| F["Knowledge Agent"]
    C -->|Other| G["General Response"]

    D --> H["Pydantic Validation"]
    H --> I["Google Sheets Ledger"]

    E --> I
    E --> J["Budget & Spending Analysis"]

    F --> K["ChromaDB Vector Database"]
    K --> L["RAG Knowledge Retrieval"]

    I --> M["Financial Insights"]
    J --> M
    L --> N["Knowledge-Based Response"]

    M --> O["Final AI Response"]
    N --> O
    G --> O
```

## Project Structure

```text
Personal-Finance-Monitoring-Agent/
│
├── Personal_Finance_Agent.ipynb
│
└── README.md
```

The project is currently implemented as a Google Colab notebook organized into six workshop days.

## Six-Day Development Journey

| Day | Topics Covered | Implementation |
|---|---|---|
| Day 1 | LLM and System Prompts | Basic finance assistant and prompt-injection guard |
| Day 2 | Groq API and Python | Transaction data structures and financial calculations |
| Day 3 | LangChain | Prompt templates, chains, conversation history and testing |
| Day 4 | Structured Output and Tools | Google Sheets integration, Pydantic validation and finance agents |
| Day 5 | RAG and Memory | ChromaDB knowledge retrieval and conversational memory |
| Day 6 | Intent Classification and LangGraph | Multi-agent workflow and conditional routing |

## Installation and Setup

### Prerequisites
- Google account
- Google Colab
- Groq API key
- Google Sheets access

### Step 1: Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd Personal-Finance-Monitoring-Agent
```

### Step 2: Open the Notebook

Upload `Personal_Finance_Agent.ipynb` to Google Colab.

### Step 3: Configure Groq API Key

1. Obtain an API key from https://console.groq.com/
2. Open Google Colab.
3. Navigate to the Secrets tab.
4. Add a secret named:

```text
GROQ_API_KEY
```

5. Enable notebook access to the secret.

Never hardcode API keys or upload them to GitHub.

### Step 4: Install Dependencies

Run the following command in a Google Colab cell:

```bash
pip install langchain langchain-groq langgraph
pip install chromadb gspread pydantic
pip install openai
```

### Step 5: Connect Google Sheets

Authorize Google account access when prompted by Google Colab.

The notebook creates or connects to a Google Spreadsheet named:

```text
Personal Finance Transactions
```

The spreadsheet acts as the transaction ledger.

### Step 6: Execute the Notebook

Run the notebook cells sequentially from Day 1 to Day 6.

## Example Interactions

### 1. Adding a Transaction

**User:**

> Add an expense on 2026-11-29 for Coffee and snacks, ₹350, category Food.

**Expected action:**
- Validate transaction details.
- Check for duplicates.
- Save the transaction to Google Sheets.

### 2. Monthly Spending Analysis

**User:**

> Give me my monthly spending summary for November 2026.

**Expected response includes:**
- Total income.
- Total expenses.
- Remaining balance.
- Savings rate.
- Highest expense category.

### 3. Budget Monitoring

**User:**

> Check my November spending and identify unusual expenses.

**Expected action:**
- Retrieve November transactions.
- Compare category expenses against budgets.
- Compare spending against historical averages.
- Identify potential overspending.

### 4. General Financial Knowledge

**User:**

> What is the 50/30/20 budgeting rule?

**Expected action:**
- Retrieve relevant information from ChromaDB.
- Generate a knowledge-based response.

### 5. General Conversation

**User:**

> Good morning!

**Expected response:**

A friendly greeting explaining the assistant's capabilities.

## Responsible AI and Safety

The assistant follows several financial safety principles:

- Does not claim to have direct bank account access.
- Does not invent transaction records or financial figures.
- Uses recorded transaction data for personal financial analysis.
- Validates transaction information before saving.
- Prevents duplicate transaction entries.
- Does not silently modify or delete existing transactions.
- Separates general financial knowledge from personal transaction records.

## Current Limitations

- Transactions are entered through conversational interaction; automatic bank synchronization is not implemented.
- Google Sheets is used as the transaction storage system.
- Financial knowledge is based on a predefined knowledge collection.
- Conversation memory uses in-memory checkpointing and is not permanent across fresh runtime sessions.
- The current implementation runs in Google Colab rather than a deployed web application.
- Unusual spending detection uses a rule-based historical comparison rather than a trained anomaly-detection model.

## Future Enhancements

- Interactive web dashboard for financial visualization.
- Automated transaction categorization.
- CSV and bank statement uploads.
- More advanced anomaly detection using machine learning.
- Monthly financial report generation.
- Savings goal tracking.
- Recurring payment and subscription monitoring.
- Personalized financial recommendations.
- Persistent conversational memory.
- Multi-user support with secure data isolation.
- Notifications for budget overruns.

## Project Objective

The objective of this project is to demonstrate how Agentic AI can move beyond basic question-answering and perform meaningful financial tasks through tool usage, structured data validation, knowledge retrieval, memory, and intelligent workflow orchestration.

The goal is to build an intelligent financial companion that helps users understand where their money goes and make more informed budgeting decisions.

---

**Developed as part of a 6-Day Agentic AI Workshop.**

**Technologies:** Python | Groq | LangChain | LangGraph | ChromaDB | Google Sheets
