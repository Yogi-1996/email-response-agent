# Email Agent — Agentic AI Response System

An autonomous AI agent that reads incoming customer emails, classifies them by priority, drafts personalized responses using RAG-backed memory, schedules them for dispatch, and presents everything through a Streamlit UI.

---

## What It Does

```
Inbox Folder
     │
     ▼
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌───────────────┐    ┌──────────────┐
│   PARSE     │───▶│   CLASSIFY   │───▶│   CONTEXT   │───▶│     DRAFT     │───▶│   SCHEDULE   │
│ .eml / .txt │    │ LLM (Groq)   │    │  ChromaDB   │    │  LLM (Groq)   │    │ Priority     │
│             │    │ sentiment    │    │  RAG memory │    │  personalized │    │ queue logic  │
└─────────────┘    │ urgency      │    │  history    │    │  reply        │    └──────┬───────┘
                   │ priority     │    └─────────────┘    └───────────────┘           │
                   └──────────────┘                                                    ▼
                                                                               ┌──────────────┐
                                                                               │    PERSIST   │
                                                                               │  ChromaDB    │
                                                                               └──────────────┘
```

---

## Project Structure

```
email_agent/
│
├── app.py                      # Streamlit UI — run this
├── main.py                     # Core orchestration + process_folder()
│
├── models/
│   ├── email.py                # EmailObject
│   ├── classification.py       # ClassificationObject
│   ├── context.py              # ContextObject, CustomerMetadata, PreviousReply
│   ├── draft.py                # DraftObject
│   ├── schedule.py             # ScheduleObject
│   └── workflow.py             # WorkflowState (ties all models together)
│
├── services/
│   ├── parser_service.py       # Parses .eml and .txt files
│   ├── classifier_service.py   # LLM-based email classification
│   ├── context_service.py      # ChromaDB RAG — store and retrieve history
│   ├── draft_service.py        # LLM-based reply generation
│   ├── scheduler_service.py    # Priority-based dispatch scheduling
│   └── validation_service.py  # Draft content validation
│
├── llm/
│   ├── client.py               # Groq + Instructor client setup
│   ├── schemas.py              # ClassificationSchema, DraftSchema
│   ├── prompts.py              # CLASSIFIER_PROMPT, DRAFT_PROMPT
│   └── exceptions.py          # LLMServiceError
│
├── chroma_db/                  # Persisted vector store (auto-created)
├── agent.log                   # Run logs (auto-created)
└── requirements.txt
```

---

## Setup

### 1. Clone and create virtual environment

```bash
git clone <your-repo>
cd email_agent
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set your API key

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
```

Or export it directly:

```bash
# Windows
set GROQ_API_KEY=your_groq_api_key_here

# macOS / Linux
export GROQ_API_KEY=your_groq_api_key_here
```

Get a free Groq API key at [console.groq.com](https://console.groq.com).

---

## Running

### Streamlit UI (recommended)

```bash
streamlit run app.py
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

1. Enter the full path to your emails folder in the sidebar
2. Click **Run Agent**
3. Click any email in the sidebar to view results

### Command line

```bash
python main.py
```

Edit the folder path at the bottom of `main.py`:

```python
results = process_folder(r"D:\your\emails\folder")
```

---

## Requirements

```
streamlit
groq
instructor
chromadb
sentence-transformers
pydantic[email]
beautifulsoup4
python-dotenv
```

---

## Agent Orchestration

Each email runs through a 6-step sequential pipeline inside `run_workflow()`:

| Step | Service | What happens |
|------|---------|-------------|
| 1 | `EmailParserService` | Parses `.eml` headers, body, attachments or reads raw `.txt` |
| 2 | `ClassifierService` | Calls LLM to detect sentiment, urgency (1–10), intent, category, spam probability, priority label |
| 3 | `ContextService` | Embeds the email body, queries ChromaDB for past interactions from the same sender |
| 4 | `DraftService` | Calls LLM with email + classification + historical context to generate a personalized reply |
| 5 | `SchedulerService` | Assigns send time and queue status based on priority and confidence scores |
| 6 | `ContextService.store_workflow` | Persists the resolved interaction to ChromaDB for future context retrieval |

State is carried through the pipeline in a `WorkflowState` Pydantic model.

---

## Email Prioritization Logic

Classification uses `llama-3.3-70b-versatile` via Groq with structured output (Instructor):

| Priority | Urgency | Examples |
|----------|---------|---------|
| Critical | 9–10 | Production outages, security incidents, legal issues |
| High | 7–8 | Billing errors, blocked integrations, escalations |
| Medium | 4–6 | Feature questions, unexpected behavior |
| Low | 1–3 | General inquiries, feedback |

Emails are sorted by priority in the UI sidebar (Critical → Low).

---

## Scheduling Logic

Send time is determined by priority after draft generation:

| Priority | Send delay | Approval required |
|----------|-----------|-------------------|
| Critical (no escalation) | 5 minutes | No — auto-queued |
| Critical (with escalation) | 5 minutes | Yes |
| High | 30 minutes | Yes |
| Medium | 2 hours | Yes |
| Low | 4 hours | Yes |
| Blocked (spam / low confidence) | Immediate hold | Yes |

A draft is **blocked** if:
- Spam probability ≥ 0.6, or
- Confidence score < 0.5

---

## RAG Memory

`ContextService` uses ChromaDB with `sentence-transformers/all-MiniLM-L6-v2` embeddings.

After each successful workflow, the following is stored as a memory document:

```
Customer Issue: <category>
Problem: <email body>
Impact: <priority label>
Resolution: <generated reply>
```

On the next email from the same sender, the top-3 most similar past interactions are retrieved and injected into the draft prompt — giving the LLM context about the customer's history.

---

## UI Overview

| Tab | Contents |
|-----|----------|
| Email | Full headers and body |
| Classification | Category, intent, sentiment, urgency/confidence/spam score bars, LLM reasoning |
| Draft | Generated reply, tone, model metadata, confidence and hallucination risk scores |
| Schedule | Send time, queue status, dispatch window countdown |
| Context | Customer metadata, sentiment history, historical interactions |

---

## Logs

All runs are logged to `agent.log` in the project root.

- `INFO` — meaningful per-step summaries (sender, priority, draft tone, send time, etc.)
- `DEBUG` — body previews, full draft text, history previews
- Third-party transport logs (`httpcore`, `httpx`, `groq`) are suppressed to `WARNING`

---

## Known Limitations

- `customer_name` and `tier` are always `unknown` — name extraction from email signatures is not yet implemented
- No actual email sending — scheduling is simulated (dispatch time recorded, no SMTP)
- ChromaDB deduplication is not enforced — reprocessing the same file will add duplicate entries to the vector store