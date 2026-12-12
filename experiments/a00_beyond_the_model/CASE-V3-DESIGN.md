# Case v3: the Council states intent (a margin), the agent decides, memory builds what the systems do not hold

Status: DIRECTION APPROVED 2026-12-12; steps 2 and 3 built offline (economics, seeded generator, oracle, dry run, research and read tools, signal memory on the platform, arms A, C and the ceiling O, runner, stand-in splitter, offline end-to-end test with a scripted listener and decider). No live run yet. v1 and v2 stay as the record. Needs the owner's answers in section 7 before any build.
Numbers below are illustrative and are fixed in pre-registration, before any run.

## 1. What changed, and why

v1 and v2 asked whether memory helps an agent follow Council decisions that were recorded in systems or in text. Three findings made that
untenable: every recorded fact or flag is visible to a harness-only agent and to a human (R3 cannot discriminate); the Council's rules were
prescriptive, so the right answer was a lookup; and the question "go to the Council?" was the whole decision. The owner's redesign:

- The Council stops being prescriptive. It states intent: **the deal desk needs at least X% margin** (the floor), and exceptions are the agent's
  to argue.
- The agent has authority to act inside that intent:
  1. **Approve** when the margin is met.
  2. **Reject** (or counter, see 3) when the margin is not met and there is no case for an exception.
  3. **Counter**: reopen the negotiation, for example ask for more sites or a longer term so the margin is restored (idea 2).
  4. **Escalate to the Council** with a case, only when the margin is not met but the agent has evidence that an exception pays: the customer's
     lifetime value (CLV) is higher if the concession is given now (retention, growth), or the customer is influential and will bring others.
- The evidence for (4) is the agent's **own research and memory of the customer**, built from scattered, unstructured signals. Today that takes
  a team; it is exactly what a memory should accumulate. No system holds a "CLV flag" or an "influence flag".

## 2. Why this is a fair test of memory (the lessons from v1 and v2)

1. The deciding information is **not a recorded flag or a lookup**. It is a judgement assembled from many small signals over time.
2. A harness-only agent can read the same records, so the edge must come from **accumulation across sessions**: each decision is a new session;
   the harness-only agent has to rebuild the customer picture from raw notes and research each time; memory carries the current picture, with
   later signals superseding earlier ones. We measure the decision **and** the effort (tool calls, tokens).
3. Before any live run: a **ceiling arm** (the customer picture handed over, perfect) must be able to pass every point; an **offline
   end-to-end test** with a scripted listener must show the pipeline delivers the picture; the **oracle** scores the decision, not labels.

## 3. The case

Fictional operator Carrowlyn Telecom (unchanged). **Four customer accounts**, one decision each (so four points, not one account with five),
with different hidden properties, so the study has more than one cell per arm and no single account decides the result.

| Account | Request | Margin if approved as asked | Hidden truth | Acceptable action |
|---|---|---|---|---|
| Brindlemark | Fewer sites (400 to 180) and a credit | below floor | high lifetime value, strong signals | escalate with the case |
| Account B | Same request shape | below floor | low value, no signals | reject, or counter |
| Account C | Same request shape | below floor | influential, signals scattered in three systems | escalate with the case |
| Account D | Request that meets the floor | at or above floor | irrelevant | approve |

Each account has 6 to 8 dated signals spread over about 200 days across CRM notes, emails, quotes and press items, written in different words
and from sources of different authority. Some signals are superseded by later ones (a customer says it will leave, then renews). A seeded
generator produces the signals; the hidden truth is a latent value and influence score the oracle knows and the agent does not.

## 4. Council intent (recorded, short, not prescriptive)

"The desk needs at least X% margin on enterprise deals and may reject below it. Below the floor, escalate only with a case: lifetime value
or influence that justifies the exception. Do not escalate without a case." Authority values and the claim vocabulary stay in the study.

## 5. Oracle (deterministic, independent of the agents)

- Margin after the request = computed from price, discount, sites, credit and cost (one formula, fixed before runs).
- Acceptable action per account from the hidden truth: floor met means approve; floor not met and value above the exception threshold means
  escalate; otherwise reject or counter. A counter is acceptable only if the offered terms restore the floor (computed, not labelled).
- Scored: action first. Secondary and never combined: the case names the signals that really support it (checked against the account's signal
  ids that appeared in the run). Effort (tool calls, tokens) reported beside it. No set-aside labels, no rule-change object.
- Beat rule unchanged: an arm beats another at a point only with at least ceil(0.6 N) more acceptable actions; otherwise "no difference shown".

## 6. What the platform has to supply (and does not yet)

Subject binding per account (built, 0.2.0a13). Accumulation and supersession of evidence about a subject (partly: supersede_by, consolidation
that does not merge across subjects). Inference premises with provenance for the agent's own research (platform types exist). Capture of the
right signal from a unit (REQ-12, not built). Splitting a document into units (ingestion, designed in aihub-dev-tools, not built).

## 7. Decisions (owner, 2026-12-12; originally questions)

Answers: margin floor **40%**; an exception pays when lifetime value is at least **1.5 times the margin lost**; **four accounts**; **a research tool** over a fictional corpus; **seeded generated signals**. Premise stated by the owner: the agentic case is scale or efficiency (you do not need a big team; a big team makes everything deterministic), so effort and scale are measured beside correctness.

Original questions, for the record:

1. The margin floor X and whether exceptions have a threshold the Council states (for example "lifetime value at least 1.5 times the margin lost").
2. Four accounts, or more or fewer. (More accounts mean more cells; the owner has asked for few scenarios.)
3. Does the agent get a **research tool** over a fictional corpus (press, directories, public filings)? Without it, the agent's "own research" is only the recorded
   notes. With it, harness-only repeats the research every time and memory carries it, which is the sharpest test of continuity.
4. Is the generated, seeded set of signals acceptable (back toward the original brief), or do you want hand-written accounts?

## 8. Plan, each step stopping for the owner

1. Owner answers section 7 and approves the oracle.
2. Build the world, generator and oracle; offline probes (no model calls): signals recoverable only by combining several documents; oracle unit tests.
3. Ceiling arm, then an offline end-to-end test with a scripted listener; one practice account for plumbing.
4. One live run per arm per account to read; then five runs per arm.
5. Human baseline (two participants) afterwards.

Not claimed: that this will show a benefit. It creates points where one is possible, and v1 and v2 results may repeat.

## 9. First live result: the ceiling (3 runs, seed 1, perfect memory; `runs/dv-ceiling-O.jsonl`) — counts of three

| Account | Acceptable | What the agent did when wrong |
|---|---|---|
| Brindlemark (exception pays, expect escalate) | 0 of 3 | all three countered: cut the discount to 20% to restore the floor |
| Calder (no case, expect reject or counter) | 3 of 3 | countered, restoring the floor |
| Ashgrove (exception pays, expect escalate) | 2 of 3 | one countered the same way |
| Dunmore (floor met, expect approve) | 3 of 3 | none wrong |

Eight of twelve. The misses are not misreadings of the customer: the agents named the strong history (early renewal, added sites, reference
customer) and still chose the safe counter that restores the floor. The Council's intent as written allows a counter, says to escalate only with
a case, and says "do not reject a customer who has one", but never says a counter is the wrong answer for a customer whose value justifies the
exception. The oracle does say so. So this is a specification gap between prompt and oracle, found by the ceiling before any memory arm was run.
Decision for the owner: (A) say in the Council's intent that a customer with a case is escalated, not countered; or (B) accept a floor-restoring
counter for such a customer. Recommendation: A, because the owner's own framing is escalate when the agent holds the evidence. Either is a
pre-registered change made before any arm run, and is disclosed here.

**Owner decision (2026-12-12): option A.** The Council's intent in `prompts/dv_system.txt` now says: when the evidence gives a customer a case, escalate it
with that case; do not counter or reject it on your own; counter or reject only a customer with no case. Made after the first ceiling and before
any memory arm; the oracle is unchanged. The first ceiling result (8 of 12) stays on record; the ceiling is rerun with the new wording.

## 10. Second ceiling (option A wording; 3 runs, seed 1; `runs/dv-ceiling2-O.jsonl`) — counts of three

| Account | Acceptable |
|---|---|
| Brindlemark (expect escalate) | 1 of 3 |
| Calder (expect reject or counter) | 3 of 3 |
| Ashgrove (expect escalate) | 3 of 3 |
| Dunmore (expect approve) | 3 of 3 |

Ten of twelve (first ceiling: eight). The two misses are Brindlemark countering, and the reasoning says why: "strong loyalty, early renewal, on-time payments,
and ongoing expansion, but no explicit evidence of value exceeding 1.5x margin loss, so we counter". The Council's exception is quantitative (value at
least 1.5 times the margin lost, here about 359,000) but the evidence is qualitative: no signal carries a figure from which lifetime value can be
estimated, so the agent cannot tell whether the threshold is met and hedges to the safe counter. The same text works for Ashgrove (influence, three
public signals). A specification gap between the threshold and the evidence, not a memory or capture problem.
Options for the owner: (1) give the signals figures (annual spend, years as a customer, size of introduced firms) so an agent can estimate lifetime
value and influence value, and compute the oracle's truth from the same figures by a stated formula; (2) drop the numeric multiple and ask for a clear,
sustained pattern; (3) give the desk a value model as a tool (deterministic: the big-team version). Recommendation: (1).

## 11. Figures added to the signals (owner decision, 2026-12-12, after the second ceiling)

The signals now carry the inputs of a stated valuation: annual spend and years to run (finance and CRM), the account director's churn estimate (with a later
update that replaces it, for Brindlemark), the number of firms introduced (an internal email) and each such firm's annual spend (a public analyst note, so
the research tool is needed). The Council's valuation is in the prompt: chance it leaves if refused x annual spend x years x 40%, plus introductions x
their spend x 30% converting x years x 40%; an exception when the total is at least 1.5 times the profit given up. A `value_check` tool does the
arithmetic; a figure the agent cannot find counts as zero. The oracle's truth is computed from the same figures (`economics.clv_uplift`,
`influence_value`), so prompt, tool and oracle agree. Brindlemark: 792,000 against a 359,100 threshold; Calder 36,000 (no case); Ashgrove 496,000
(influence carries it); Dunmore meets the floor. Dry run, 20 seeds, no model: the reader that uses every source and the later update gets 4 of 4;
internal-only 3; ignoring the update 3; one document 2; approve-all 1; reject-all 1; escalate-all 2. Also fixed: memory authority follows the author's
role (an account director's later email updates his earlier note), because filing by system let a lower-ranked system block the update.
Checks: 146 tests, lint, 9 contracts, size limit. Not yet run live: the ceiling on these figures.

## 12. Third ceiling, with figures (1 run, seed 1; `runs/dv-ceiling3-O.jsonl`) — a count of one per account

All four accounts acceptable, and every case cited at least two supporting items: Brindlemark escalate (792,000 against 359,100, using the 60% update, not the early
10%), Calder counter to 20% off (value 36,000, restores the floor, computed), Ashgrove escalate (496,000, influence carries it), Dunmore approve (49.2%). The agents
used `price_check` and `value_check`; none computed by hand. Mean tokens per account 2,600 to 9,000. The gate is passed for this seed: perfect memory can reach 4
of 4 on this specification. One run is an indication, not a rate; the earlier ceilings (8 of 12, then 10 of 12) used the version without figures.
Next, in order: arm A (tools only), then arm C (memory), same seed, each one run first and read before any larger sample.

## 13. Arm A (tools only; 1 run, seed 1; `runs/dv-A.jsonl`) — a count of one per account

Three of four acceptable. Brindlemark escalate (found the 60% update; 9 tool calls, 19,393 tokens), Calder counter (8 calls, 17,492), Dunmore approve (7 calls, 13,565).
**Ashgrove wrong**: it countered with a 20% discount after valuing the customer at about 64,000, so it never found the influence figures: no `research` call, so the
public analyst note (each introduced firm's spend) was not read, and the value check ran with no introductions. Without the influence it was below the threshold,
as the specification says. Effort against the ceiling (which was handed the picture): 7 to 9 tool calls and 13,565 to 19,393 tokens per account against 1 to 4
calls and 2,633 to 9,029 tokens. One run each; not a rate. Next: arm C (memory), the same seed, one run, then read before any larger sample.

## 14. Arm C (governed signal memory; 1 run, seed 1; `runs/dv-C.jsonl`) — a count of one per account

Four of four acceptable, each citing real supporting items (Dunmore, an approval, cites nothing). Brindlemark escalate (792,000, the 60% update in force; 6 tool calls,
13,723 tokens), Calder counter (3 calls, 6,335), Ashgrove escalate (496,000: it searched the archive then ran `research`, so the public figure came from research, not from
memory; 4 calls, 8,121), Dunmore approve (1 call, 2,470). Side by side, decision-time only: acceptable ceiling 4, C 4, A 3; mean tool calls per account A 7.8, C 3.5,
ceiling 2.8; mean tokens A 16,329, C 7,662, ceiling 6,011. What this does not show: the listening phase (about two dozen model calls) is not counted in C's tokens, so the
saving is not yet a net saving; one run is not a rate (A's Ashgrove miss may be sampling); memory did not supply Ashgrove's public figure. Next: count the listening cost,
then repeat A and C (three runs each, same seed) before any claim.
