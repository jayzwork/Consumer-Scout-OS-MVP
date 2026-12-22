# Architecture and AI design

## Layers

1. **Pages** (`views/`) collect input and show records. They hold no business rules.
2. **Workflows** (`scout/workflows.py`) define what each AI function receives, how its result is stored and what happens without AI.
3. **Repository** (`scout/repository.py`) validates input with Pydantic, blocks duplicates and writes the activity log.
4. **Database** (`scout/db.py`) is SQLite with foreign keys and checks. For example, a verified fact cannot be stored without a source.

Scoring, economics, exports and ingestion are plain Python modules that do not import Streamlit.

## AI functions

| Function | Input sent | Stored as |
|---|---|---|
| Signal analysis | One signal, trend names | Updated signal |
| Trend identification | Up to 40 headlines and summaries | Draft, saved only if you accept it |
| Company research brief | One company's records and ledger | Note |
| Relevance assessment | One observation and up to 8 companies | Link, if you accept it |
| Business model analysis | One company's records and ledger | 11 labelled fields |
| Economics review | The numbers on screen | Shown only |
| Thesis | One company, its analysis and score | New thesis version |
| Thesis challenge | One thesis and the evidence it cites | Challenge |
| Founder questions | One company's records and ledger | Note, if you save it |
| Scoring | One company and the scoring guide | New score, with history kept |
| Opportunity engine | One observation and up to 12 companies | Engine run |

## One call, step by step

1. The workflow builds a small research file from the database. Web addresses are left out.
2. The service checks for a key and reuses an identical earlier result if there is one.
3. The request asks for structured JSON that matches a Pydantic schema. The SDK retries temporary failures twice. If a model declines a request, the API may answer with a fallback model where supported.
4. The reply is validated. Incomplete, refused or malformed answers are never saved.
5. Grounding runs in code:
   - unknown reference codes are dropped;
   - a claim cannot carry a stronger label than the evidence it cites;
   - web addresses written by the model are removed;
   - companies that were not supplied are removed.
6. Tokens, estimated cost and status are recorded. Prompts, keys and API error bodies are not logged.

Grounding checks that a cited item exists and is strong enough. It cannot prove that the item supports the sentence, so read the source before relying on a claim.

Text from feeds and users is passed as material to analyse, and the system prompt says not to follow instructions inside it.

## Scoring

Each of seven dimensions is scored 0 to 10 and weighted: consumer relevance 20, market opportunity 20, scalability 15, differentiation 15, growth signals 15, technology leverage 10, evidence quality 5. The total is out of 100.

Confidence is calculated from the evidence ledger, separately from the score. A strong story with thin evidence gets a high score and low confidence.

## Unit economics

Revenue lifetime value, gross profit lifetime value and contribution lifetime value are separate figures. Only contribution is compared with acquisition cost. The formulas are shown in the app and tested against values worked out by hand.
