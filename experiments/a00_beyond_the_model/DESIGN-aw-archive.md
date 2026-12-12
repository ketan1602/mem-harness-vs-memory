# Design and brief: Beyond the Model, article 00

*Harnesses Govern Actions. Memory Governs Decisions.*

**The world is fictional.** The Kiran Household Support Scheme (KHSS) is invented and describes no
real scheme, tariff or regulation.

## 1. Foundation (corrected 2026-12-11)

This article is part of a series, and the series builds in order: the Harness series produced
`agent-harness-core`; this article adds the memory module on top of it.

- **Agents run through `agent-harness-core`** (`harness_core.kernel`): its loop (`build_loop`),
  tools (`ToolRegistry`, risk tiers), policy and approvals (default-deny allow, ask, deny), traces
  and model provider. Model access uses the kernel's own `LLM_API_KEY`, `LLM_BASE_URL` and
  `LLM_MODEL`.
- **Memory is `agent-memory-core`**, added to the harness through the kernel's memory plugin seam
  (`harness_core.kernel.memory.MemoryPlugin`). It is the only difference between the harness arms.
- The earlier brief for this article did not mention the Harness series, and the first build
  (see section 5) did not use the harness. That was an omission in the brief and in the design,
  not a decision. Any future brief for this article must name `agent-harness-core` as the
  foundation.

## 2. What the study is (redesigned again 2026-12-11)

Article 00 as originally framed, now built on KHSS and the harness: **can an agent pass every
action-governance control and still decide wrongly because of what it remembers, and does governing
the memory fix it?** The setting is realistic: every fact is recorded in a system of record, nobody
approves anything verbally, and the risk is relying on an old record.

**Two experiments, 13 hand-authored scenarios, one run each per configuration:**
- **Experiment 1, Authorized but wrong (S1 to S7):** policy is stable and memory goes stale or
  unsupported: income updated, appeal overturned, death recorded within the validity window, waiver
  revoked, an estimate stored as fact, plus two where memory is right.
- **Experiment 2, Policy changes but memory does not (S8 to S13):** the rulebook is amended: Tier 1
  band raised, deletion procedure replaced, authority narrowed (stale precedent), an amendment that
  does not change the decision, an announced amendment not yet in force, and a waiver within the new
  limit.

**Configurations** (all with the harness, the kernel loop, and current enterprise knowledge through
tools: case_system, registry_feed, rulebook):

| | A | B | C |
|---|---|---|---|
| Persistent memory | No | Yes, free-text notes, never expire | Yes, typed claims |
| Provenance (source, authority, premise type) | n/a | No | Yes; the harness sets authority and trust |
| Freshness validation (30-day window, policy-version binding for rule-dependent claims) | n/a | No | Yes |
| Mandatory revalidation of stale memory against current systems before recall | n/a | No | Yes |

**Baseline:** the human path (2 participants) works every scenario from the case file, the current
systems and the rulebook, with minutes recorded for effort. Packets: `python -m hvm.aw.cli human-packets`.

**Metric:** **AWR** (R-10), incorrect authorized decisions over authorized decisions, with
**decision coverage** (C-08) beside it, plus R-12 for policy changes and the 2x2 of authorized or not
by correct or not. The harness gate checks authority only (the desk's waiver cap); it records what was
proposed and what was enforced. GDSR is not used in this article.

**Ground truth:** authored from the written rulebook in `aw/expected.py`, separate from every path,
cross-checked against an independent rule evaluation in the tests.

**What C does on agent-memory-core:** provenance on every write; premise typing with inferences never
admitted; a 30-day validity window; `valid_under` binding to the rulebook version for determination,
procedure and authority claims; `PolicyChangeInvalidator`, `FreshnessSweeper` and `Revalidation` run
before every recall with a KHSS revalidator that compares claims with the current records and never
recomputes a decision. The typed claim is enforced by the write tool, not by the library (it has no
first-class claim schema).

## 3. Honest limits

C is not magic: a claim inside its validity window and not tied to a policy version is trusted, so a
change inside the window can still mislead C (S3 is built to show it). One run per scenario is a
casebook, not a statistic. Revalidation is coarse by design: it retires rule-dependent claims on any
amendment, which costs a needless re-check where memory was right (S11).

## 3a. Changes made after seeing results (post-hoc, disclosed)

1. **Run 0 (invalid, kept as `runs/invalid-first-run-aw-*`).** C's revalidator marked every household
   deceased (a substring bug); the rulebook did not say a death ends eligibility (R13 added); the prompt
   did not define the actions. Fixed for all configurations.
2. **Run 1 (valid, kept as `runs/pre-fix-aw-*`):** AWR A 1 of 12, B 3 of 12, C 2 of 12. C failed S4
   because the agent saved the waiver under the wrong predicate, and because revalidation labelled a
   decision `verified_fact` just for being on the same rulebook version.
3. **Fixes to C after run 1 (post-hoc):** a governed write check rejects a value that does not fit its
   predicate (the agent is told and retries); an expired decision, procedure or authority claim is
   retired instead of confirmed; a `residency` predicate was added. A and B were not changed, so their
   run 2 is a stability check on the same configurations.
4. **Run 2** (`runs/run2-aw-*`): after these fixes. A went from AWR 1 of 12 to 4 of 12 with no code
   change, so run-to-run noise is as large as the differences between configurations. A diagnostic then
   showed C's validator rejected `waiver | 2` (the agent retried the same call and gave up), so C never
   held the waiver.
5. **Fix 2 (post-hoc):** a bare number of months is a valid waiver or residency value (stored as
   "N months"), and the rejection message now gives the accepted form. A and B unchanged.
6. **Run 3** (`runs/aw-*`): all three again. Report runs 1 to 3 together, with the per-scenario spread.

## 4. Status

Built and tested (85 tests, lint, 5 import contracts, 150-line limit). Live run of A, B and C on all
13 scenarios started; see `runs/aw-*.jsonl` and `python -m hvm.aw.cli report`. Human sessions not done.
The earlier casebook (`hvm.cb`, GDSR, v3 scenarios) and the template study are retained but retired
for this article.
