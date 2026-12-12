# mem-harness-vs-memory

Code, prompts and design notes for the worked example in *Beyond the Model: harnesses govern actions, memory governs decisions* (article 00).

The example is an enterprise deal desk at an invented telecom operator. Four invented customers each ask for a discount and a credit, then ask again after new evidence arrives. The right action for each of the eight decisions follows from what the desk has learned about the customer over time, and a hidden truth (which the agents never see) scores it. The same case is run three ways: a person at the desk, an agent harness alone, and the same harness with a governed memory. Read `experiments/a00_beyond_the_model/final/SETUP-ONE-PAGER.md` first for the premise and the scene.

This is a worked example, not a benchmark. Everything in it (operator, customers, figures, truth) is invented.

## What is here

| Path | What it is |
|---|---|
| `src/hvm/dv/` | The case used for the article: economics, seeded generator, oracle, tools, memory arm, agent arms, runner, table and packet builders, command line |
| `src/hvm/dd/`, `aw/`, `cb/`, `oracle/`, `generator/`, ... | Earlier designs, kept as the record of how the case was reached (see `DESIGN.md`) |
| `prompts/` | The prompt files the agents use (`dv_*.txt` for the article's case) |
| `tests/` | The tests, including offline end-to-end runs with a scripted listener and decider |
| `experiments/a00_beyond_the_model/` | Design notes, the requests made of the memory library and the harness, and `final/` (protocol, setup page, results page, packets) |
| `DESIGN.md` | The running design record, including every defect found and every change made after a result |

Not committed, by design: `.env` (secrets), `runs/` (live run outputs) and `archive/` (dated copies of results).

## Requirements

- Python 3.12 or later.
- Two libraries from the same project, installed first: `agent-memory-core` (0.2.0a22 or later, with its `shacl` extra) and `agent-harness-core` (3.2.0 or later). `pyproject.toml` points at sibling checkouts for development; adjust those two paths to wherever you keep them.
- For live runs: a chat-completions endpoint that supports tool calls and a seed (the article's run used `openai/gpt-oss-120b`).

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e "../agent-memory-core[shacl]" -e "../agent-harness-core"   # adjust the two paths
pip install -e ".[dev,llm]"
cp .env.example .env     # then fill it in; .env is never committed
```

`.env` holds `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_TEMPERATURE` (0.3 for the article's run) and `LLM_SEED` (1234). `LLM_CLIENT` (default `openai:OpenAI`) names the client class as `module:Class`; set `LLM_STRIP_V1=true` if your client adds `/v1` itself and your URL already ends in it.

## Check the setup (no model, no cost)

```bash
pytest -q                      # tests, including offline end-to-end runs of the whole pipeline
ruff check src tests
lint-imports                   # layer rules (for example: agents never see the scoring code)
python scripts/check_lines.py  # 150-line file limit
python -m hvm.dv.dryrun_o      # scripted readers over 20 seeds: only the one that combines the outcome history gets 4 of 4
python -m hvm.dv.trace --account Brindlemark --seed 1   # one customer from capture to decision, printed as a story
```

The development environment was a Python 3.12 virtualenv with both libraries installed editable; a from-scratch install on a clean machine was not verified.

## Reproduce the article's final run

Seed 2, two requests per customer, temperature 0.3, a 14-step budget per decision. The protocol declared beforehand is `experiments/a00_beyond_the_model/final/FINAL-RUN-PROTOCOL.md`.

```bash
# the harness alone ("A") and the harness with governed memory ("C"); one run each
python -m hvm.dv.cli run --arm A --runs 1 --seed 2 --outcomes --rounds 2 --out runs/final-harness.jsonl
python -m hvm.dv.cli run --arm C --runs 1 --seed 2 --outcomes --rounds 2 --out runs/final-memory.jsonl

# the person at the desk: write the packets, have a person fill in an answer form (or use a simulated analyst), then build the table
python -m hvm.dv.cli packets --seed 2 --out final-human
python -m hvm.dv.cli table --seed 2 --harness runs/final-harness.jsonl --memory runs/final-memory.jsonl \
    --human final-human/answers-P1.json --out final-results.md
python -m hvm.dv.cli score --results runs/final-harness.jsonl runs/final-memory.jsonl --seed 2 --outcomes   # per-arm detail
```

Expect the actions to be stable and the path (tools, tokens, wording) to vary: the model is sampled, and in testing it did not repeat word for word even at temperature 0. The article's results are one recorded run; yours will differ in detail. The scoring is done by the oracle only, and a decision with no parseable answer is a miss, never a default action.

`--arm O` runs a diagnostic (the agent is handed a complete, calibrated picture); it is not part of the article's comparison.

## How the pieces fit

- The **harness** (`agent-harness-core`) supplies the loop, the tools, the default-deny policy and the guards (for example, it aborts a decision after three identical tool calls in a row).
- The **memory** (`agent-memory-core`) takes in each record as it arrives, ties it to the customer or director it is about, turns recorded outcomes into a calibrated figure with the evidence behind it, replaces an estimate that a later one overrides, keeps what research finds, and states what it does not hold. The study supplies only the meaning of the records (`src/hvm/dv/calibration.ttl`) and an extractor that reads each note's figures.
- The **oracle** (`src/hvm/dv/oracle.py`) is independent of the agents; an import rule enforces it.
