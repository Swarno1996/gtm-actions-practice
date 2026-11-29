<p align="center">
  <img src="docs/assets/half-hour-tide.jpg" alt="The half-hour tide: a hand-inked tide clock. The outer dial is one day in UTC with a tick for each of the 48 runs; a red bell at 07:00 marks the daily digest. The inner ring is one run: a machine is rented, the repo is cloned, leads are scored A, B or C, data is committed back, the machine is deleted. The memory lives in the repo." width="100%" />
</p>

# gtm-actions-practice

Inbound lead scoring as a small Python pipeline that GitHub Actions runs every 30 minutes. A lead goes in as a CSV row; it comes out scored, tiered and routed, with a GitHub issue for every tier A lead and a daily digest that alerts when the pipeline goes quiet. No server, no database: the repository is the memory.

It is the inbound counterpart of [gtm-prospecting-engine](https://github.com/Swarno1996/gtm-prospecting-engine), and a reference for [GTM-Atlas](https://github.com/Swarno1996/GTM-Atlas) patterns P12 (deterministic score with an LLM second opinion) and P27 (digest with a zero alert).

## What happens to a lead

```mermaid
flowchart LR
    A(["row in data/leads.csv"]) --> B{"seen before?<br/>id = hash of email"}
    B -->|yes| Z["skip"]
    B -->|no| C{"intake guard<br/>name, email, website"}
    C -->|missing field| E["printed, run turns red,<br/>retried next run"]
    C -->|ok| D["normalize URL,<br/>fetch homepage"]
    D --> F[["rule score 0 to 5<br/>DACH, industry, size"]]
    F --> G>"Claude second opinion<br/>only if a key is set"]
    G --> H{"tier"}
    H -->|A: 4 or 5| I["GitHub issue"]
    H -->|B: 2 or 3| J[("nurture_queue.csv")]
    H -->|C| K[("leads_log.csv only")]
    I --> K
    J --> K
```

The rule score always runs and always explains itself. The model may override it with a bounded score and a one sentence reason; if the reply cannot be parsed, the rule score stands. A dead domain or a bot block (403) scores 0 with the reason, and the run still succeeds.

## One run, start to finish

```mermaid
sequenceDiagram
    autonumber
    participant C as cron (*/30, UTC)
    participant R as fresh runner
    participant Repo as this repo
    participant W as lead websites
    participant L as Claude (optional)
    participant I as Issues
    C->>R: start enrich.yml
    R->>Repo: checkout, install
    R->>W: fetch each new lead's homepage
    R->>L: second opinion, if ANTHROPIC_API_KEY is set
    R->>I: issue per tier A lead
    R->>Repo: commit data/ back
    Note over R: the machine is deleted, only the commit remains
```

## The daily digest

`digest.yml` runs at 07:00 UTC, counts the leads of the last 24 hours by tier, writes `reports/digest_<date>.md` and posts the table to the run summary. Zero leads is an **ALERT** and opens an issue; a healthy day stays quiet, so the alerts keep meaning something (set `NOTIFY_HEALTHY=true` to get an issue every day).

## Files

| Path | What it is |
|---|---|
| `scripts/enrich_leads.py` | the pipeline: guard, normalize, fetch, score, tier, route |
| `scripts/daily_digest.py` | the digest and its zero alert |
| `scripts/common.py` | CSV helpers, `.env` loading, GitHub issue and job summary |
| `data/leads.csv` | the inbox; add rows here |
| `data/leads_log.csv`, `data/nurture_queue.csv` | the memory, committed by the workflow |
| `reports/` | one digest per day |
| `.github/workflows/enrich.yml`, `digest.yml` | the two crons, with concurrency and least privilege permissions |
| `.github/workflows/test.yml` | unit tests on every push |
| `tests/test_scripts.py` | 14 tests: URL normalization, intake guard, tiers, rule score, lead ids, digest |
| `docs/PRACTICE_GUIDE.md` | step by step: create the repo, run locally, read the logs, add a secret, break it on purpose |
| `docs/assets/source/tide.py` | draws the plate above |

## Run it

```bash
pip install -r requirements.txt pytest
python scripts/enrich_leads.py                 # process new rows in data/leads.csv
DRY_RUN=true python scripts/enrich_leads.py    # score only, write nothing
python scripts/daily_digest.py
pytest -q
```

Optional settings live in `.env` locally and in repository secrets on GitHub: `ANTHROPIC_API_KEY` and `CLAUDE_MODEL` for the second opinion, `ICP_DESCRIPTION` to describe your own ideal customer, `NOTIFY_HEALTHY` for daily issues.

## Design choices

- **Fail loudly at the boundary.** A row with an empty required field stops at the guard with its name, the run turns red, good rows are still saved, and the bad row is retried until fixed.
- **Every lead once.** The id is a hash of the lower case email, so reruns and overlapping schedules never double count; `concurrency` stops two runs writing the log at once.
- **Numbers from rules, words from the model.** The model is optional and fenced: a bounded integer, a sentence, a fallback.
- **Silence is a failure.** The digest alerts on zero instead of reporting "all good" every day.

MIT licensed.
