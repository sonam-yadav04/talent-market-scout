
<img width="1825" height="736" alt="Screenshot 2026-12-31 141251" src="https://github.com/user-attachments/assets/4fcce41c-b97e-47ba-89de-1f4704dd9612" />
<img width="1917" height="773" alt="Screenshot 2026-12-31 143728" src="https://github.com/user-attachments/assets/41327699-3f52-487d-982f-ad5ca5050590" />
<img width="1855" height="780" alt="Screenshot 2026-12-31 143741" src="https://github.com/user-attachments/assets/4855b906-448f-4f10-bc3d-b9787b24a3b3" />
# Talent Market Scout Agent

A human-in-the-loop AI agent, built with **LangGraph** and **LangChain**, that turns a hiring request (a role and a location) into an evidence-backed **talent market brief**: how many jobs are open, what they pay, which skills employers ask for, and how hard the role will be to hire.

Every number in the brief is computed in plain Python from real job postings. The LLM reads text and writes words; it never produces a figure.

Job data: the [Adzuna API](https://developer.adzuna.com).

---

## Contents

1. [What it does](#what-it-does)
2. [How it works](#how-it-works)
3. [Design decisions](#design-decisions)
4. [Project structure](#project-structure)
5. [Setup](#setup)
6. [Running it](#running-it)
7. [The brief](#the-brief)
8. [Tests](#tests)
9. [Sample runs](#sample-runs)
10. [Edge cases handled](#edge-cases-handled)
11. [Known limitations](#known-limitations)
12. [What's next](#whats-next)

---

## What it does

Given a request such as *"Data Analyst, Bangalore"*, the agent:

1. **Checks the request.** If it is ambiguous (for example "Engineer, Texas"), the graph **pauses** with `interrupt()`, asks 1 to 3 targeted questions, and resumes with the answers. A clear request skips the pause.
2. **Plans the search**: title variants, location, country, date range.
3. **Fetches real postings** from Adzuna through a LangChain `@tool`, and removes duplicates.
4. **Broadens the search** (at most 2 retries) if there are too few postings.
5. **Analyses the postings**: demand, compensation, skills.
6. **Writes a structured brief** as JSON and Markdown: summary, insights with confidence tags, recommendations, hiring outlook, and run notes.

---

## How it works

### The graph

```
START -> intake -> check_clarity --(unclear)--> clarify (interrupt) --+
                        |                                              |
                     (clear)                                           |
                        v                                              |
                   plan_search <---------------------------------------+
                        v
                  fetch_postings --(too few, retries < 2)--> broaden_search --+
                        ^                                                     |
                        +-----------------------------------------------------+
                        |
                  (enough, or retries used up)
                        v
                 analyse_batches -> write_brief -> END
```

| Node | Job | Uses LLM? |
|---|---|---|
| `intake` | Reset the fields later nodes fill in | No |
| `check_clarity` | Decide whether the request is clear enough to search | Yes (structured output) |
| `clarify` | Pause and wait for the user's answers (`interrupt`) | No |
| `plan_search` | Turn request and answers into a search plan | Yes (structured output) |
| `fetch_postings` | Run the searches, handle failures, deduplicate | Yes (tool calling) |
| `broaden_search` | Widen the search, cheapest change first | No |
| `analyse_batches` | Build the facts sheet (`stats`) | Yes (skill extraction only) |
| `write_brief` | Assemble the brief and write the summary | Yes (summary and title only) |

### Two routing decisions (conditional edges)

1. **Clear or ask?** If `check_clarity` produced questions, go to `clarify`; otherwise go straight to `plan_search`.
2. **Enough postings?** If fewer than 30 postings and fewer than 2 retries used, go to `broaden_search` and fetch again; otherwise continue to analysis. The retry counter lives in the state, so the loop always ends.

### Human-in-the-loop

- `clarify` calls `interrupt({"questions": [...]})`. The graph stops, and its state is saved by the checkpointer.
- The caller shows the questions, collects answers, and resumes with `Command(resume=answers)` on the **same `thread_id`**.
- When a node resumes, it restarts from its first line. So `clarify` contains nothing but the interrupt: any LLM call before it would run twice.
- The checkpointer is `MemorySaver`: paused runs live in the memory of the running process.

### Broadening the search

| Retry | What changes |
|---|---|
| 1 | Fetch a second page per title and widen the date range from 30 to 90 days |
| 2 | Widen the location to the whole country |

Every step is written to the run notes. After retry 2 the brief says that results are no longer limited to the requested location, and confidence is lowered by one level.

---

## Design decisions

**The LLM reads, Python counts.** Salary statistics, skill counts, employer rankings and recency are computed in `analysis.py`. The only LLM step in the analysis is reading each posting and listing its skills. The LLM that writes the brief sees only sentences that Python has already produced, so it cannot introduce a number.

**Tool calling, with a code-side check.** The model chooses the arguments for `search_jobs`, but models do not reliably make several calls in one reply. The code works out which (title, page) combinations are missing and adds them, and forces the plan's location, country and date range onto every call. What the model skipped is recorded in the run notes.

**Skill coverage is measured honestly.** Adzuna returns truncated descriptions, so most postings name no skills. Skills are counted over only the postings that named some, and the brief says so ("16 of the 20 postings that list skills").

**Failures are loud.** Skill extraction retries once and reports short or empty answers. Failed searches are recorded per call. If the brief-writing LLM fails, a template summary is used and the run notes say so.

### Confidence tags

Each insight carries the number of postings it rests on, and its tag follows that number.

| Tag | Postings behind the insight |
|---|---|
| High | 30 or more |
| Medium | 10 to 29 |
| Low | fewer than 10 |

If the location was widened to the whole country, every tag is lowered by one level.

### Hiring outlook

One rating per brief, from three demand signals (one point each):

| Signal | Point if |
|---|---|
| Volume | 60 or more postings |
| Freshness | 40% or more of dated postings are from the last 7 days |
| Competition | the top 3 employers hold under 30% of postings (many employers are chasing the same people) |

0 to 1 points gives **Favourable**, 2 gives **Competitive**, 3 gives **Hard to fill**. With fewer than 10 postings the market cannot be read, so the rating is a neutral **Competitive**, and the reason says so. The thresholds are judgement calls, not measured values, and the outlook looks at demand only (see limitations).

---

## Project structure

```
talent_market_agent/
├── backend/
│   ├── app/
│   │   ├── state.py        # typed graph state (TypedDict)
│   │   ├── schemas.py      # Pydantic models: clarity, plan, skills, brief
│   │   ├── prompts.py      # all prompts
│   │   ├── llm.py          # builds the chat model from .env
│   │   ├── tools.py        # Adzuna search as a LangChain @tool, with disk cache
│   │   ├── extraction.py   # batched LLM skill extraction with retry
│   │   ├── analysis.py     # dedupe, salary, skills, employers, recency (pure Python)
│   │   ├── rules.py        # confidence tags and hiring outlook
│   │   ├── brief.py        # assembles the brief and renders Markdown (pure Python)
│   │   ├── nodes.py        # graph nodes
│   │   └── graph.py        # StateGraph, routing, checkpointer
│   ├── main.py             # FastAPI service (/run and /resume)
│   ├── streamlit_app.py    # Streamlit UI (rename to match your file)
│   ├── tests/              # unit tests and demo scripts
│   └── requirements.txt
├── samples/                # two sample runs (JSON + Markdown)
├── docs/                   # one-page write-up
├── .env.example
├── .gitignore
└── README.md
```

---

## Setup

Requirements: Python 3.11 or newer.

```bash
git clone <your-repo-url>
cd talent_market_agent/backend

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create the environment file at the **repository root** (not inside `backend/`):

```bash
cp ../.env.example ../.env
```

| Variable | Purpose |
|---|---|
| `LLM_PROVIDER` | Provider name for `init_chat_model`, for example `groq` |
| `LLM_MODEL` | Model name from your provider's docs. It must support tool calling and structured output. |
| `GROQ_API_KEY` | Key for the provider you chose. Use the variable your provider's LangChain package expects (for example `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`). |
| `ADZUNA_APP_ID` | Adzuna application id (free at developer.adzuna.com) |
| `ADZUNA_APP_KEY` | Adzuna application key |

Never commit `.env`.

**Adzuna free tier.** The free key has a daily call limit. Every Adzuna response is cached on disk in `backend/.cache/`, so repeating a search costs no call. The cache has no expiry: delete the folder to force fresh data.

---

## Running it

### Streamlit UI

```bash
cd backend
streamlit run streamlit_app.py
```

Enter a role and a location. If the agent needs more information, the questions appear in a form; submit your answers and the run continues. The finished brief is shown on the page, saved under `samples/<role>-<location>/`, and offered as JSON and Markdown downloads. The UI runs the graph in the same process; it does not call the API below.

### API

```bash
cd backend
uvicorn main:app --reload
```

Interactive docs are at `http://localhost:8000/docs`. Run a **single worker**: paused runs are kept in the memory of the process, so a second worker would not find them.

**`POST /run`** starts a run.

```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"role": "Engineer", "location": "Texas"}'
```

Response when the agent needs more information:

```json
{
  "status": "needs_input",
  "thread_id": "3f2b8c1e-...",
  "questions": ["Which type of engineer?", "Which city in Texas?"]
}
```

Response when the run finishes:

```json
{
  "status": "completed",
  "brief": { "...": "..." },
  "brief_markdown": "# Talent Market Brief\n..."
}
```

**`POST /resume`** continues a paused run with the answers, in the same order as the questions.

```bash
curl -X POST http://localhost:8000/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "3f2b8c1e-...", "answers": ["Software", "Austin"]}'
```

It returns the same two response shapes as `/run`. A second pause is possible in principle, so clients should loop until `status` is `completed`.

---

## The brief

Output is available as validated JSON (Pydantic) and as Markdown.

| Section | Contents | Written by |
|---|---|---|
| Summary | 2 to 3 sentences on the market | LLM (template if the LLM fails) |
| Insights | Findings, each with a confidence tag and the number of postings behind it | Python |
| Recommendations | Job title, salary band, top skills to lead the job description with | Python (title chosen by the LLM from the plan's titles) |
| Hiring outlook | Favourable, Competitive or Hard to fill, with a one-line reason | Python |
| Run notes | Questions asked and answers given, postings analysed, assumptions, warnings | Python |

---

## Tests

```bash
cd backend
pip install pytest
python -m pytest -v
```

The unit tests use fake graphs and fake LLMs, so they cost nothing and make no network calls. They cover the analysis functions, the routing and broaden logic, skill extraction (merging, retries, failures), the date filter and cache keying, the brief assembly, and the analysis node.

Scripts named `tests/demo_*.py` call the real LLM and, in some cases, the real Adzuna API. They are for manual checks and are not collected by the test runner. Run one with, for example, `python -m tests.demo_analyse`.

---

## Sample runs

| Folder | Request | What it shows |
|---|---|---|
| `samples/<clear run>/` | Data Analyst, Bangalore | A clear request that goes straight through |
| `samples/<ambiguous run>/` | Engineer, Texas | The clarifying pause, with the questions and answers in the run notes |

Each folder has `brief.json` and `brief.md`. The questions the agent asked, and the answers given, are part of the run notes inside both files.

---

## Edge cases handled

| Situation | Behaviour |
|---|---|
| Ambiguous request | The graph pauses and asks 1 to 3 questions; the answers shape the search plan |
| Duplicate postings across searches | Removed by id and by normalised title, company and location |
| Too few postings | Broaden loop, capped at 2 retries, with each step recorded in the run notes |
| Zero postings | The skills LLM call is skipped; every statistic returns an explicit "no data" value; the brief says so |
| Predicted salaries | Excluded from "disclosed pay" and counted separately |
| Mixed salary units | Monthly and hourly figures are converted to yearly using plausible ranges per country; implausible values are excluded; counts of both go in the run notes |
| No pay data | No salary band is suggested, and the insight is tagged Low |
| Large result sets (including more than 200 postings) | Skills are extracted in batches of 10, so the context window is never exceeded |
| Malformed or empty LLM output | One retry; short or empty answers are reported in the run notes |
| A search call fails | The error is recorded and the other searches continue |
| Summary LLM fails | A template summary is used, and the run notes say so |
| LLM suggests a title outside the plan | Replaced by the plan's first title, and noted |

---

## Known limitations

- **Truncated descriptions.** Adzuna returns the first 500 characters of each description, so only a minority of postings name any skills. Skill percentages describe the postings that list skills, not the whole market.
- **Salary units are guessed.** Adzuna does not label pay as yearly, monthly or hourly. The agent infers the unit from the size of the number and reports how many values it converted.
- **The hiring outlook uses demand only.** There is no data on the supply of candidates, and the thresholds are judgement calls, not validated values.
- **The model makes one tool call at a time.** The code fills in the other searches, which is reliable but means the model has less freedom than a free agent loop.
- **A skills batch can still fail.** Groq sometimes rejects a reply that has the right content in the wrong format. After one retry the batch is reported as failed in the run notes.
- **No automatic retry with backoff for API errors.** Failed searches are recorded and skipped, not retried.
- **Paused runs live in memory.** `MemorySaver` loses all paused runs when the process restarts, and the API only works with a single worker. A production setup needs a database-backed checkpointer.
- **Unknown thread ids.** `/resume` does not yet check that the thread exists.
- **The cache never expires.** Cached postings can be arbitrarily old.
- **Coverage depends on Adzuna.** Some countries and small locations have few postings, and the salary ranges are defined for India and the United States only.

---

## What's next

- Retry with exponential backoff for rate limits and timeouts.
- A second pause where the user approves or edits the search plan before any API calls are spent.
- Run skill-extraction batches in parallel with LangGraph's `Send` API.
- A database-backed checkpointer, and validation of thread ids in the API.
- Cache expiry, and a second jobs source.
- Fetch full descriptions where the source allows it, to improve skill coverage.
- Long-term memory (a LangGraph store) for user preferences such as currency.
- Store the posting ids behind each insight, so a reader can trace a finding to its postings.
