# Consumer Scout OS

**Discover signals. Identify opportunities. Build conviction.**

An AI-native research workspace for early-stage consumer investing, focused on India. It takes one observation about how consumers are changing and carries it through to companies worth studying, a written thesis, a sceptic's reply and a founder pipeline.

![Overview](docs/screenshots/overview.png)

This is a portfolio project. The included data is an initial research dataset built from public sources, not proprietary research or investment advice.

## Why it exists

Consumer investors read a lot and remember little of why they believed something. News trackers list events. Chatbots produce confident prose with no trail. Neither helps you decide which founder to call next.

Consumer Scout OS keeps the reasoning attached to the evidence:

- Every claim has one of five labels: verified fact, source-supported observation, analytical interpretation, user-entered assumption, or unknown.
- Every score shows its reasoning, its sources and what is missing.
- Every thesis can be challenged by a sceptical investment committee member.
- Claude works only from the records it is given. Code removes any reference or company it was not given.

It is built for investment associates, scouts and analysts who cover consumer companies.

## Workflow

```mermaid
flowchart LR
    A[Consumer signal] --> B[Emerging trend] --> C[Company discovery]
    C --> D[Business analysis] --> E[Investment thesis] --> F[Founder pipeline]
    E --> G[Thesis challenge] --> E
```

## Features

| Area | What you can do | Needs an API key |
|---|---|---|
| Guided Demo | Follow a protein signal to a pipeline decision in 11 steps, about six minutes | No |
| Opportunity Engine | Turn one observation into market view, business models, companies, thesis, founder questions and a validation plan | For new observations. One full example is saved, and keyword matching works without a key |
| Overview | See metrics, signals, themes and watchlist, each linked to its record | No |
| Opportunity Radar | Search, filter, score and add companies; read public feeds; compare reported economics | Only for Claude scoring and signal analysis |
| Consumer Trends | Weigh evidence for and against each trend; create and edit trends | Only for trend identification and relevance checks |
| Company Research | Profile, business model, unit economics calculator, competition, evidence ledger, notes | Only for Claude analysis |
| Investment Thesis | Read, edit, version and export a 16-section memo as PDF or Markdown | For generated theses and challenges. Drafts from stored records work without a key |
| Founder Pipeline | Board, table, interactions, follow-ups and activity log | No |
| Settings | Model, usage and cost, CSV exports, backup, restore, reset, source list | No |

### Screenshots

| Opportunity Engine | Thesis challenge |
|---|---|
| ![Opportunity Engine](docs/screenshots/engine.png) | ![Thesis challenge](docs/screenshots/thesis-challenge.png) |

| Reported economics | Founder pipeline |
|---|---|
| ![Reported economics](docs/screenshots/economics-map.png) | ![Founder pipeline](docs/screenshots/pipeline.png) |

## Quick start

You need Python 3.11 or later.

```bash
git clone https://github.com/jayzwork/Consumer-Scout-OS-MVP.git
```

```bash
cd Consumer-Scout-OS-MVP
```

```bash
python -m venv .venv && source .venv/bin/activate
```

On Windows, activate with `.venv\Scripts\activate` instead.

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

The app opens at http://localhost:8501. It creates and fills its SQLite database on first run. No other setup is needed.

New here? Choose **Start the guided demo** on the home page, or read the [demo walkthrough](docs/DEMO.md).

## Configuration

All settings are optional. Copy the example file and edit it:

```bash
cp .env.example .env
```

| Variable | Purpose | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Turns on live Claude analysis. Create one in the [Claude Console](https://platform.claude.com) | not set |
| `SCOUT_MODEL` | Default model | `claude-opus-5-6` |
| `SCOUT_DB_PATH` | Database location | `data/scout.db` |
| `SCOUT_PUBLIC_DEMO` | Gives each visitor a private temporary copy of the data | `false` |
| `SCOUT_AI_PASSCODE` | Visitors must enter this before running live analysis | not set |
| `SCOUT_AI_SESSION_LIMIT` | Live Claude calls allowed per browser session | `25` |

The default model needs 30-day data retention on the Anthropic account. Choose Claude Sonnet 5.6 or Haiku 5.5 in Settings if you want lower cost. Each AI button shows an estimated cost before you click, and an identical request is reused at no cost.

Keep keys in `.env` or in your host's secret store. `.env` and `.streamlit/secrets.toml` are ignored by Git.

## Deploy

The app is ready for Streamlit Community Cloud. In short: create an app from this repository with `app.py` as the main file, then paste your settings under **Secrets**. See [the deployment guide](docs/DEPLOYMENT.md) for the exact steps and for protecting your API key on a public site.

## Architecture

```mermaid
flowchart TB
    UI[Streamlit pages<br/>app.py, views/, scout/ui/] --> WF[Research workflows<br/>scout/workflows.py]
    UI --> REPO[Repository<br/>validation, duplicates, activity log]
    WF --> AI[AI service<br/>prompts, schemas, grounding, cache, cost]
    WF --> REPO
    AI --> CLAUDE[(Claude API)]
    REPO --> DB[(SQLite)]
    FEEDS[Public RSS feeds] --> ING[Ingestion<br/>robots.txt, filtering] --> REPO
    UI --> CALC[Scoring, economics, exports]
```

| Path | Contents |
|---|---|
| `app.py` | Entry point and navigation |
| `views/` | One file per page |
| `scout/ui/` | Theme, shared components, charts, forms |
| `scout/ai/` | Prompts, output schemas, context building and the Claude service |
| `scout/repository.py`, `scout/db.py` | Domain operations and SQLite schema |
| `scout/scoring.py`, `scout/economics.py` | Transparent scoring and unit economics |
| `scout/ingestion.py`, `scripts/` | RSS ingestion and the scheduled refresh |
| `scout/seed_data/` | The initial research dataset, as reviewable Python files |
| `tests/` | Automated tests |

More detail: [architecture and AI design](docs/ARCHITECTURE.md) and [data and sources](docs/DATA.md).

**Stack:** Python, Streamlit, Anthropic Claude API, SQLite, Pandas, Plotly, Pydantic, Feedparser, Beautiful Soup and Requests, ReportLab, GitHub Actions.

## Tests

```bash
pip install -r requirements-dev.txt
```

```bash
pytest
```

The suite covers the database, search and filters, scoring, economics, validation, exports, ingestion, missing-key behaviour, AI output checks, every page and the full guided demo. AI tests run the real SDK against a local stand-in server, so they need no key and cost nothing.

## Limits

- Financial figures come from press reports of company filings. The filings themselves were not opened.
- Some sources were seen only as search summaries. **Settings, Sources** marks each one.
- Seed theses and scores were drafted with AI assistance and are judgements, not facts.
- No market sizes are quoted, because none could be verified.
- Company matching without a key uses keywords, so it can miss relevant companies.
- There are no user accounts. Run it for yourself or as a public demo, not as a shared team database.
- Streamlit Community Cloud does not keep local files permanently. Download a backup from Settings to keep your work.
