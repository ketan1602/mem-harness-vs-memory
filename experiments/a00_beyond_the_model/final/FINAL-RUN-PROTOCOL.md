# Final run for the article: protocol, declared before the run (2026-12-13)

Purpose: one clean run of the case, for illustration in the article. It is not a benchmark and no rate is claimed.

- **Case**: the outcomes version of case v3, four customers, each asking twice (Day 195 and Day 300), seed **2**. Seed 2 was not used to build or tune anything (development used seeds 1 and 3); it was only checked offline with scripted readers.
- **Columns**: a person at the desk today; the harness alone; the harness with governed memory.
- **Model and settings** (same for both harness columns): openai/gpt-oss-120b through a hosted model service, temperature 0.3, seed 1234, a budget of 14 steps per decision.
- **Prompts frozen** (first 16 hex of sha256):
  - prompts/dv_system_outcomes.txt fbfa55483290a9bd
  - prompts/dv_system_c.txt 18a31a0bd1190df7
  - prompts/dv_decide.txt 3f87479cb0cfc4b3
  - prompts/dv_listen.txt c42474de50e1f63b
- **Memory column**: the model listens to the desk's own records as they arrive and saves what it judges lasting; memory is built by agent-memory-core 0.2.0a22 (capture, reviewer promotion, calibration, premises); public findings from research are kept automatically; the picture states what it does not hold. Listening is counted in the effort.
- **Scoring**: the oracle only (acceptable action against the hidden truth). A run with no parseable answer is a miss, never a default action.
- **One run each, results published as they come**, including misses. If a run crashes I stop and report, and any fix and rerun is disclosed. No prompt, code or setting changes after this point for this run.
- **Person at the desk**: packets for two participants are prepared from the same documents (no memory, no tool, a calculator); that column stays "awaiting participants" until they answer. No human result is estimated or simulated.
- **Known limits**: a model that varies from run to run (at temperature 0 the endpoint still does not repeat exactly); effort varied up to three times for the same decision in earlier probes; fictional operator and customers, names not yet checked against real organisations; the hidden truth is a modelling assumption of the study.
- **Code state**: no git repository (files archived in archive/results-2026-12-13)

## Addendum, 2026-12-13: the person-at-the-desk column is simulated, and the first packet was defective

The owner has no participants, so this column is simulated: two independent language-model analysts, each given only its packet (the Council's intent, the desk's records and public items up to the request day, the outcome reviews, the request) and arithmetic, with no memory, no tool and no
access to the oracle or the other columns. They are not people; the column is labelled "simulated". Their own estimates of active working minutes are the analysts' estimates. First attempt: the packet used the phrase "profit given up" without defining it (the harness has a tool that states it); analyst 2 computed 453,600 where the harness gives
239,400, and analyst 1 noted the gap. That was my defect. The first answers are kept in `final/human/first-packet-undefined-profit-given-up/` and in the archive; the packet now defines profit given up, and both analysts were rerun on it. A caveat that stays: a packet hands the analyst the relevant records
in one place, while the harness arms must find them within a 14-step budget; a real desk assembles its own records too.
