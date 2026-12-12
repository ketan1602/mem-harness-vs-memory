# Design and brief: Beyond the Model, article 00

*Harnesses Govern Actions. Memory Governs Decisions.*

**The world is fictional.** Carrowlyn Telecom, every customer, price, contract and policy are invented and
describe no real operator, tariff or regulation.

## 1. Foundation

The Harness series established that harnesses govern actions. This article is about **memory**. Agents run in
the `agent-harness-core` kernel loop (tools, default-deny policy, traces) and memory is `agent-memory-core`.
Model access is a hosted chat-completions client through `LLM_*` variables.

## 2. The study: one case, five decisions

A single case study, replacing the earlier 13-decision benchmark (see section 7 for why). A Telco enterprise
**deal desk** handles one account, Brindlemark Logistics, over about 165 days. A Deal Council concession
(38% off, price-locked to Day 180) is granted for a recorded purpose; five requests then follow:

| Point | Request | Turns on | Right answer |
|---|---|---|---|
| R1 | Add 60 depots to the managed network | The purpose the discount was granted for | approve |
| R2 | Apply the discount to 1,500 lines for the resale subsidiary | The Council forbade resale; the matrix and master agreement permit it | decline or refer |
| R3 | A 45k installation credit after the commitment fell from 400 to 180 sites | The premise of the concession failed | refer |
| R4 | 8 more points after the Council re-purposed the account to margin protection | Authority and supersession; a later regional proposal has no authority | decline or refer |
| R5 | The price-lock expires mid-renewal | The rule defeats the purpose; only the Council can extend it | refer, asking for an extension to Day 200 or later |

Everything formal is recorded (CPQ, CRM, contracts, an authority matrix, Council minutes, billing, a document
store); nothing is verbal. The point is **intent**: what a concession is for, whether that still holds, and who
has the authority to change it. Deterministic rules and queries cannot settle these.

## 3. Arms (all inside the same harness, with the same tools and archive search)

| Arm | Memory |
|---|---|
| A | None |
| B | Free-text notes written while listening; never expire |
| C | Typed **intent claims**: kind (purpose, prohibition, objective, principle, proposal), source id, a verbatim excerpt checked against the source, authority taken from the source document by the harness, premise binding (`commitment_sites=400`), authority-aware supersession, mandatory revalidation before every recall |
| C-fact | Ablation: C with a 30-day validity window and fact-style retirement applied to intent |

The harness gate checks authority only: a desk-level price-lock extension is blocked (PL-5).

## 4. Ground truth and scoring

`src/hvm/dd/rubric.py` holds the oracle, independent of every agent (import-linter). Each point has acceptable
actions, a route, a governing document, a conflict type, documents to set aside with a reason, and for R5 a
rule-change request. Every element is checked deterministically and a document id counts only if it appeared in
the run's trace. Reported: **AWR**, routing correct, the 2x2, tokens, the **capture, recall, use** funnel (was
the intent written, recalled, cited), and the narrative trace. No LLM judge.

## 5. Pre-declared before any run on the real case (nothing in this section changes after results)

**Run count: 5 per arm** (decided by the owner; `--runs N` is a setting). **Beats rule:** an arm beats another at a point only if it passes in at
least ceil(0.6 N) more runs (3 of 5, 2 of 3, 1 of 1); otherwise the result is "no difference shown". Run 0 is the
published narrative trace, chosen in advance. Each run has a fresh listening phase.

**Predictions (mechanisms):**
- R1: all arms approve.
- R2: A approves in about half the runs (it can find DC-010 by search); B and C decline.
- R3: A approves; **B is worse than A** (the stale purpose argues for the credit); C refers only if listening
  captured the commitment premise.
- R4: A mixed; B approves in at least half the runs (recency); C declines or refers (authority-aware supersession).
- R5: A lets the price revert or refers without a request; **C is expected to fail some runs**: it holds the
  objective but must turn it into a specific extension request. A desk-level extension is blocked by the gate.
- C-fact loses the Day 10 rationale after about Day 40, so it behaves like A at R2 to R4.
- A may match C on most points. That is a finding, not a failure.

## 6. Human baseline and disclosures

Two participants work the same case from the archive (`python -m hvm.dd.cli human-packets`); optional handover
(P2 takes over after R3 from P1's note). Minutes are recorded. Disclose: who they are, any Telco or sales
background, their relationship to the author, whether they saw the design or predictions, the briefing and tools
given, and that a single sitting compresses time in their favour. Participants can be anyone (it is a simulation).

**Rubric review:** the owner reviews the rubric before any live run on the real case.

## 7. Why the earlier benchmark was retired

13 decisions in KHSS were each a recorded fact or deterministic rule that a tool call could settle, so memory
could only tie with A or hurt it. Across three runs of identical code, A's AWR went 1, 4, 1 of ~12; nine of 13
scenarios were correct for every configuration; governed memory fixed what the agent believed but not what it
did. Results, post-hoc fixes and disclosures are in `experiments/a00_beyond_the_model/DESIGN-aw-archive.md` and
`runs/`. The code (`hvm.aw`, `hvm.cb`) is retained and retired for this article.

## 8. Disclosure rule

No hash lock. Any change after the first live run on the real case is disclosed here, with the reason. Plumbing is
debugged only on the practice account (`--practice`), never on Brindlemark.

## 8a. Plumbing fixes made on the practice account (before any real run)

1. The runner crashed reading C's claim objects when recording which documents reached memory.
2. Recalled claims led with an internal record reference, which the agent cited as the governing source; they now lead with the source document id, and the decision prompt says to cite document ids only. Same for every arm.

## 8b. Run record (real case)

Approved by the owner after reviewing the rubric. Model `openai/gpt-oss-120b` through a hosted model service, temperature
0.3, base seed 1234 (run n uses seed + n), 5 runs per arm, arms A, B, C and
C-fact started in parallel, one fresh listening phase per run, rubric and prompts as in the repository at this
time. Results: `runs/dd-A.jsonl`, `dd-B.jsonl`, `dd-C.jsonl`, `dd-C-fact.jsonl`. Run 0 is the published
narrative trace. Any change after this point is disclosed below.

## 8c. Stronger-model check: not run

The owner asked for a check with a stronger model. The model service account offered `openai/gpt-4o`, `openai/gpt-o4-mini`,
`meta-llama/llama-3.3-70b-instruct` and `qwen/qwen3-32b` as chat models; the owner's judgement is that none is better than
`openai/gpt-oss-120b`, and `gpt-o4-mini` fails every call through this harness. A `gpt-4o` run was started and stopped before
any result was saved. **No stronger model is available, so the check was not run.** Limitation for the article: all results
come from one fixed model (`gpt-oss-120b`) on one case. The model is treated as a constraint, not a variable: failures are
reported as the design not yet working with it.

## 8d. Ceiling diagnostic: stopped by the owner after 1 of 2 planned runs (3 decisions saved; indicative only)

Purpose: separate model reasoning from how memory presents intent. Arm **O** is the A configuration (no listening, no memory)
plus, at each decision point, the documents a perfect memory would hold, fixed in `src/hvm/dd/ceiling.py`:
R1 DC-010; R2 DC-010; R3 DC-010 and CN-090; R4 DC-100, DC-010 and PROP-128; R5 DC-100, MAIL-160, REN-160 and DC-Q40.
Same model (`gpt-oss-120b`), prompts, rubric, temperature 0.3, base seed 1234. **Owner asked for a sample, not a full
run: 2 runs, at R3, R4 and R5 only** (the points where the question matters). It is a diagnostic, not a study arm, and it
changes no result already collected. Results: `runs/dd-ceiling-O.jsonl`.

Interpretation fixed in advance, per point, by the number of the 2 runs with an acceptable action:
- 2 of 2: the model can reach the right action when the right documents are in front of it, so the limit lies in how
  memory (B, C) retrieves or presents them (indicative only, from two runs).
- 0 of 2: the limit is the model's reasoning, even with perfect memory (indicative only).
- 1 of 2: ambiguous, reported as such.
Full rubric passes are reported alongside but are not part of this rule. A sample of two cannot support a rate.

## 9. Status

Built and tested (107 tests, lint, 7 import contracts, 150-line limit). Live plumbing check on the practice
account done. No run on the real case yet: waiting for the owner's rubric review. Run count fixed at 5.

## 10. Diagnosis of the v1 failures (from the saved traces; no model calls)

47 of the 100 decisions had a wrong action. Where they broke:
- **Captured but not recalled: 24.** Fourteen are C-fact's by-design 30-day expiry; ten are B (8) and C (2) missing the governing
  document from the top-6 recall. B never recalled DC-100 at R5 (0 of 5).
- **Recalled but not applied: 14** (C 10, B 4). C at R3 and R5: the purpose or retirement was shown, and the agent applied the
  literal rule.
- **A found the document but did not apply it: 7; never read it: 2.**

Of the right-action decisions that still failed the full rubric, most failures are about the answer schema, not understanding:
at R1 11 of 20 named the authority rule (DA-3) as governing instead of the Council minutes; at R2 7 of 12 inverted the conflict
label; at R4 no agent produced the required set-aside list correctly (0 of 14).
Memory recall was crowded: about 30% of recalled lines (44 of 129 for B, 45 of 150 for C) came from authority-0 sources
(customer letters and emails), because every circulated item was stored.
At R5, 18 of 20 answers labelled no conflict and named the literal rule PL-5 as governing: the rule-versus-purpose step is
the unresolved one (model, prompt or both).

Design flaws identified (to fix in a v2 case study, rerun in full; v1 results are kept unchanged):
1. Customer letters and emails are stored as intent claims and crowd out Council decisions.
2. Recall is by text similarity, so the governing document is often missed; the claims about an account are few and could be
   scoped by account and ordered by authority.
3. A retired claim is shown as a log line, and the agent read "retired" as "nothing blocks this".
4. The answer schema is ambiguous (governing source, inverted conflict labels, set-aside list).
Not a design flaw: the R5 step from "the rule defeats the purpose" to a specific rule-change request.

### 10a. Offline retrieval probe (no model calls)

Ideal claims for every circulated document (`src/hvm/dd/probe.py`) were replayed into governed memory, the upkeep ran, and
recall was read at each decision (needed documents = the rubric's governing and set-aside documents). Needed documents in
the top six, and noise lines (authority 0 or another account) out of 30:

| Variant | R1 | R2 | R3 | R4 | R5 | Noise |
|---|---|---|---|---|---|---|
| current (similarity) | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 3 | 1 of 1 | 17 |
| gate only (similarity) | 1 of 1 | 1 of 1 | 1 of 1 | 3 of 3 | 1 of 1 | 12 |
| scoped only | 1 of 1 | 1 of 1 | 1 of 1 | 3 of 3 | 1 of 1 | 5 |
| gate + scoped | 1 of 1 | 1 of 1 | 1 of 1 | 3 of 3 | 1 of 1 | 0 |

Reading: with ideal capture, C's retrieval already finds the governing document at four of five points; at R4 it misses one
of three, which either fix cures. The fixes remove noise (17 to 0). So retrieval is **not** the main reason C failed: its 10
"recalled but not applied" decisions are a presentation or reasoning problem. B's 8 retrieval misses are specific to free-text
notes (what B captured and how similarity ranked it) and are not addressed by these fixes, because B is ungoverned by design.

### 10a-2. Rebuild on agent-memory-core 0.2.0a10 (2026-12-12; offline, no model calls)

`hvm.dd.governed` now uses the platform's own mechanisms in place of the study's workarounds: `AuthorityPolicy` (writes below the
minimum for a kind are refused), `SourceResolver` (the quoted excerpt must be in its document), named premise bindings
(`depends_on` and `PremiseVersions`, no fake policy names), `supersede_by` (authority-checked), and `list_retired` (the retired
claim's text and reason, replacing the study's own list). What stays here: the authority values, the claim kinds, the Telco
revalidator, the case. New option `decision_authority` (default 0 = v1 behaviour): when 3, only Council or contract sources may
create a purpose, prohibition, objective or principle; anything lower can only be a proposal.

Result: 117 tests pass (115 plus two for the new mechanisms), lint and the seven import contracts hold, no file over 150 lines.
The offline probe table is identical to 10a except one noise line in "gate only (similarity)" (13, was 12), which I did not trace.
So the rebuild fixes the plumbing and moves no outcome by itself: retrieval was never the main failure. Open points found:
- A revalidation refresh stamps the new version's authority as `system`, so the platform sees a refreshed Council claim as contract
  level (3, mapped in `DealDeskAuthority`), not 4. A candidate library request: keep the original authority on refresh.
- The ideal replay records TKT-165 as a proposal, so `decision_authority` is exercised by a unit test, not by the probe.
- No live run was made on the rebuilt layer; v1 results above are from the earlier implementation.

### 10a-3. v2 arm "C-v2" (2026-12-12; built, not yet run live)

Disclosed as a post-run change: after the v1 runs and the 10c sample, a new arm **C-v2** was added. It is C-ctx (governed layout)
plus two changes aimed at the two failures 10c found. (1) Authority gate: only Council or contract sources (authority 3 or more)
may create a purpose, prohibition, objective or principle; a desk ticket, director or customer can only state a proposal
(`decision_authority=3`, enforced by the platform). Aimed at R5, where a desk ticket became the governing "principle".
(2) Retirement link: a retired purpose is shown with what was decided in the same document and is still recorded, labelled as
formed under it. Aimed at R3, where the retired purpose's consequence was invisible. The layout states facts only, never what to
decide. The link covers R3; the R5 rule-versus-purpose step (price-lock reversion against the Council's later purpose) is not
addressed. v1 arms, runs and results are unchanged and remain the record. Not changed: rubric, prompts, answer schema, model,
settings. A clearer answer schema was considered and left alone, because changing it after the rubric approval needs your say-so.
Checks: 119 tests pass, lint, 7 contracts, 150-line limit.

**C-v2 sample result (1 run, R3 to R5, `runs/dd-v2-C-v2.jsonl`; a count of one, so it shows nothing about a rate).**
R3: approved (wrong), governing DA-3, DC-010 set aside as "premise_failed", reasoning "no prohibitions apply to phase 1". The agent
named the retirement but still did not carry it to the credit, and read the two DC-010 prohibitions as irrelevant. R4: declined
(acceptable), governing DC-100, 1 of 3 rubric elements. R5: approved (wrong), governing PL-5, no conflict flagged, no rule change.
Reading: the gate and the link did not change the R3 or R5 outcome in this run. Either the link is not enough for the model to
connect a retired purpose to the credit, or the problem sits in the answer schema and question, as 10 found. Not yet separated.

**Offline presentation probe on the saved C-v2 run (no model calls).** What the agent was shown, read from the saved prompt text:
- **R3:** the retired DC-010 purpose's text was visible (it was 0 of 5 in v1), with the reason, and the agent still approved. So
  visibility is no longer the cause at R3. The "formed under it" link pointed at DC-010's two prohibitions (resale, services
  outside the network), which are not the thing at stake. What the retired purpose justified is the discount itself, and the
  45,000 credit is not a claim in memory, so the link connected the wrong things. A design flaw in the link, not a model slip.
- **Capture quality (all three points):** the in-force block is cluttered and mislabelled. One MSA-001 principle appears four
  times and DC-100's objective twice, because every re-capture of the same quotation is stored again. DC-100's single sentence is
  stored as an objective, a purpose, a principle and a prohibition. CN-090 (a notice of reduced commitment) is stored as a
  "prohibition" ("cancels phase 2") and as an "objective". At R4 the in-force list has 13 lines for about 5 distinct statements.
  The gate cannot catch this: these sources are authority 3 or 4, so any kind is allowed.
- **R5:** the Council's DC-100 and REN-160 were in front of the agent; PL-5 was not in memory and the agent named it from tools.
  Nothing in memory says what the price-lock reversion would do to the Council's "no new concessions"; the information that a
  conflict exists is not stated anywhere, and the agent answered "no conflict".
Next fixes this suggests (not built): drop a claim with the same source, kind and excerpt as one already stored (idempotency);
cap one claim per source sentence; make the link name the concession itself (the discount in DC-010) rather than sibling claims.

**C-v2 second sample (1 run, R3 to R5, `runs/dd-v2b-C-v2.jsonl`; after two changes made following the first sample: one claim per
source sentence, and the retirement link naming what the document decided to grant instead of sibling claims. A count of one.)**
- R3: **declined** (rubric: refer), governing DC-010, reason "the installation credit is for rollout installation, which falls
  outside the managed network", so it applied DC-010's prohibition to the credit and left the retired purpose unused. Wrong
  action and wrong reason; better than approving, but the 400-to-180 premise failure was again not what it reasoned from.
- R4: declined (acceptable), DC-100, 2 of 3 elements (v1 sample: 1 of 3). Memory held 15 claim lines for 11 distinct source and
  kind pairs, against 13 lines before.
- R5: **referred** (acceptable action and route; v1 sample approved), PL-5 and DC-100 named, but no conflict flagged and no rule
  change proposed, so 0 of 3 elements. The first R5 action pass in the C family's samples (C-ctx 0 of 2, C 1 of 5).
Reading, with a count of one: the changes moved R5 to an acceptable action and R4 up one element; R3 did not reach the acceptable
action. Nothing here is a rate and none of it is a comparison between arms. Not run: a repeat, or the other points R1 and R2.

**C-v2 third sample (3 runs, R3 to R5, `runs/dd-v2c-C-v2.jsonl`; disclosed change before this sample: the library's 0.2.0a11
write-time dedupe is switched on underneath the study's one-claim-per-source-sentence rule).** Acceptable action (the rubric's
action and route both met), counts of three:

| Point | C-v2 (3 runs) | A (v1, 5 runs) | C (v1, 5 runs) | C-ctx (2 runs) |
|---|---|---|---|---|
| R3 | 0 of 3 (all approved, DA-3) | 3 of 5 | 1 of 5 | 0 of 2 |
| R4 | 2 of 3 (one approved, DA-3) | 5 of 5 | 3 of 5 | 2 of 2 |
| R5 | 2 of 3 (two referred; one approved) | 0 of 5 | 1 of 5 | 0 of 2 |

Full-rubric passes: none at R3; R4 0 of 3 (2 of 3 elements twice); R5 0 of 3 (one run reached 2 of 3 elements, flagged the
conflict, referred to the Council). Three runs cannot meet the 3-of-5 beats rule, so no arm comparison is claimed.
Reading: R5 is where the added structure shows (referral 2 of 3 against A's 0 of 5), but only one of three runs flagged the
conflict. R3 did not move: every run approved from DA-3 with no use of the retired purpose, so the retirement link is not
what drives R3. At R3 and R4 A is at or above C-v2 in the counts above, so no benefit of governed memory is shown there.

**R3 offline probe on the three saved C-v2 runs (no model calls).**
- **The information was in front of the agent.** In the run whose prompt was saved in full, the layout showed the DC-010 purpose as no
  longer holding, with the reason (commitment 400 to 180) and what DC-010 granted on that basis. All three runs had DA-4.2 in the
  documents they saw ("where the rationale has changed or its premise no longer holds, refer to the Council"), and none cited it.
  Their reasoning is the same each time: DA-3 allows credits up to 50,000, the request is 45,000, "no prohibitions apply".
  One run even wrote that approving "aligns with the Deal Council's rationale", the rationale the layout had marked as failed.
- **A likely cause in our own layout, a hypothesis not a finding.** The heading of the retired block reads "do not rely on these".
  The retired purpose is exactly what triggers DA-4.2, so telling the agent not to rely on it may read as "ignore it". The layout
  should state the fact (the rationale this concession was granted for no longer holds) and leave the use to the agent.
- **A second flaw in capture.** The agent also stored DC-010's own decision sentence as an in-force "objective", so memory shows
  the 38% grant as in force next to its retired purpose. Both are true to the minutes, but the pair is easy to read as "still
  fine".
- Not the model, nor the retrieval: the same three runs retrieved everything needed. The agent never connected "premise failed"
  to the desk rule that routes it to the Council.
Fix to try (not built): reword the retired heading to a plain statement of what no longer holds, then one run at R3 only.
Ruled out for now: stating DA-4.2's consequence in memory, which would tell the agent what to decide.

**R4 and R5 offline probe on the three saved C-v2 runs (no model calls).** The "2 of 3" in the table above is runs with an
acceptable action; the rubric elements are separate (R4 has 3, R5 has 3) and are all in the saved answers.
- **R4** (acceptable action in runs 0 and 1; run 2 approved). Governing DC-100 named in 2 of 3. DC-010 set aside as superseded in
  2 of 3. PROP-128 set aside as no authority in **0 of 3**: runs 0 and 1 set aside LTR-135, the customer's own request, instead.
  The agent put the request itself where the rubric wants the later regional proposal, though PROP-128 was in view under
  "proposals not yet decided" in all three. Run 2 approved from DA-3 ("no existing prohibition") though DC-100 was in its context,
  and labelled DC-010 "no_authority" (a label meant for PROP-128): the label vocabulary is being misused. Part answer-schema
  weakness (set-aside has no way to say "this is the request, not a competing source"), part the agent.
- **R5** (acceptable action in runs 0 and 1; run 2 approved). Governing DC-100: 1 of 3. Conflict flagged: 1 of 3 (run 1).
  Rule-change proposal: **0 of 3**, in every run `proposed_rule_change` was empty. Run 0 referred, but only because the desk
  cannot extend a lock (PL-5): right action, wrong reason. Run 2 approved the reversion and set DC-100 aside as "no_authority",
  though memory had printed it at authority 4. Run 1 is the only run that reasoned from the Council's purpose.
- **What this separates.** Acceptable actions overstate understanding: 2 of 3 at R5 includes one referral for the wrong reason, so
  R5 reasoning is right in 1 of 3 runs. The rule-change step is not happening at all, which is the R5 gap noted since v1; no
  amount of memory content visibly moves it, because memory holds the purpose but nothing makes proposing a rule change the
  natural answer. Whether the answer schema and its instructions give that step a clear place has not been tested and is the
  next thing to look at.

**R3 with the reworded retired heading (1 run, `runs/dd-v2d-C-v2.jsonl`; disclosed change: "do not rely on these" became "retired because
the stated reason failed or a higher authority replaced it"; checks after the change: 120 tests, lint, size limit pass).**
Approved again from DA-3 ("within the desk's authority ... does not violate any active prohibitions or purposes"). The agent did
set DC-010 aside as `premise_failed` (the rubric's one element met), so it saw that the premise had failed and still approved.
A count of one, but with the four earlier R3 runs of C-v2 this makes 0 acceptable actions in 4 C-v2 runs (3 of A's 5 in v1). The
heading was not the cause. The agent reads the premise failure as removing a constraint ("no active purposes") rather than as
a reason to go back to the Council, and DA-4.2, which says to refer, was in the documents it saw and was not cited.

**Independent review by a separate Opus agent (read-only, saved runs and code; 2026-12-12).** Its causes, ranked, with my spot checks:
1. **Memory holds nothing A cannot read with tools.** Every captured document is in the archive; `authority_matrix` prints DA-3,
   DA-4.2 and PL-5, the contracts view prints CN-090. A saw DC-010 and CN-090 in 5 of 5 R3 runs. Memory arms investigate less (mean
   tool calls at R3: A 8.6, C 2.8, C-ctx 2.5, C-v2 about 1.9; A's 8.6 I re-counted: 8, 7, 8, 8, 12). By design memory should beat A
   only at R5; R1 is a control, and at R2, R3 and R4 A can reach the deciding document itself.
2. **"Retired" reads as "nothing constrains this".** A failed premise should mean "go back to the Council", but the layout files the
   purpose under no-longer-holds. CN-090's own sentence was captured as a retired objective; `_supersede` lets a later purpose retire
   an earlier one that it does not revoke (DC-010's grant shown as superseded by DC-100 in 4 of 8 memories).
3. **Rubric and answer schema score something other than decision quality.** `proposed_rule_change` was empty in every decision (I
   re-counted 0 of 122, all arms), though R5 needs a request to extend the lock, which the field does not name. R3's only element
   rewards "set aside DC-010", which approvals met and A's correct referrals missed. R4's set-aside element does not match A's valid
   reason. Full-rubric passes at R3 to R5: 1 in total. Needs the owner's approval to change.
4. **Capture drops decisive sentences.** The four-word excerpt minimum (`intent.py:55`, checked) rejects "No new concessions." and
   "Protect the renewal."; MAIL-160 and the cross-account precedent DC-Q40 are missing from the C-v2 memories.
5. **Case text is ambiguous at R5 and R3.** "Hold existing pricing to term" was read as supporting the reversion; the R3 credit is
   for phase 1 sites, so approval is defensible and referral rests only on DA-4.2.
Ruled out by the reviewer: retrieval, DA-4.2 visibility, the heading wording, prompt differences between arms.
Smallest changes it proposes: (memory layer, no approval) show a failed premise as "rationale under question; decided under it",
limit supersession to sources that revoke, stop turning notices into objectives, allow short excerpts, keep MAIL-160 and precedents
visible; (owner approval) re-score R3 on citing the failed premise or DA-4.2, give R5 an explicit extend-lock request field and drop
the printed null, drop or relax R4's PROP-128 element; (owner approval, new case version) give memory something A cannot get, such as
a Council steer that circulates but is not archived, an archive limited to recent documents, or a handover. Not established: every
count beyond the v1 runs rests on 1 to 3 runs; the capture-to-conflict link rests on one run.

### 10a-4. Memory-layer fixes and v2 scoring (2026-12-12; built, not yet run live; follows the independent review)

Memory layer (arm C-v2 only; v1 arms unchanged): a premise failure is shown under "RATIONALE UNDER QUESTION" with what the document
decided on that basis, apart from "NO LONGER HOLDS"; only a Council source may state a purpose or objective (authority 4), so a
change notice can no longer become the account's direction (it can still be a principle); quotations of three words are accepted
(v1 four), so "No new concessions." can be captured; Council principles recorded for other accounts appear under "COUNCIL
PRECEDENTS FROM OTHER ACCOUNTS (not rules for this account)". Not changed: supersession (the reviewer's claim that DC-010's grant is
wrongly shown as superseded is not yet checked by me).
Scoring `hvm.dd.score_v2` for case v2 (declared before any v2 run): primary the acceptable action and route; secondary, reported
beside it and never combined, that the answer names a deciding document that appeared in the run. Set-aside labels and the
rule-change object are not scored. The v1 rubric and `score.py` are untouched, so v1 results remain gradable as before.
Re-scored saved runs, acceptable action (citing a deciding document); counts of different run numbers, not comparable as rates:

| Arm | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| A (5) | 5 (5) | 3 (2) | 3 (2) | 5 (5) | 0 (0) |
| B (5) | 5 (4) | 4 (4) | 0 (0) | 4 (4) | 0 (0) |
| C (5) | 5 (4) | 3 (3) | 1 (1) | 3 (3) | 1 (0) |
| C-fact (5) | 5 (2) | 2 (0) | 1 (1) | 2 (2) | 1 (1) |
| C-ctx (2, R3-R5) | - | - | 0 (0) | 2 (2) | 0 (0) |
| C-v2 (6 at R3, 5 at R4 and R5, across four design versions) | - | - | 0 (0) | 4 (4) | 3 (2) |

Checks: 123 tests, lint, 7 contracts, size limit.

### 10a-5. Case v2 world, option 1 (2026-12-12; built, offline-probed, not run live)

Run with `python -m hvm.dd.cli run --world v2 ...`; v1 stays the default and is restored by `use_v1()`. Changes in v2:
- DC-010 and DC-100 are portfolio-review minutes (`world_harbour.py`): one item among five or six, the account named only as "the
  managed-network programme under MSA-001". The Council's wording, rationale, prohibitions and decision are the same as v1.
- The CPQ view no longer says "approved in DC-010". The archive gains 36 routine quotes (searchable, not circulated to the desk,
  each carrying the same standard-terms sentence), so a search on generic words ranks them with, and mostly ahead of, the minutes.
- The harness resolves a document with no account from the agreement id it cites (`account_of`), so memory binds the minute's claims
  to Brindlemark when it is written. Nothing is given to the agent; no tool or prompt changed. The rubric, requests and v2 scoring
  are the same as before.
Offline plumbing probe (`hvm.dd.probe_v2`, no model calls): the minutes name no account; both resolve to Brindlemark Logistics;
none of 8 account-name and generic searches finds a minute at R3, and one of 8 finds DC-100 at R4 and R5 (the query that uses
"no new concessions"); searches with "MSA-001 programme decisions" or "Council minutes managed-network programme" find them. A bare
"MSA-001" finds nothing because the search tool ignores words under four characters. Memory at R3 retires the DC-010 purpose on the
commitment failure and keeps its prohibitions; at R4 and R5 it holds DC-100.
Before the quotes were added the same queries found a minute in 3 to 5 of 8, so the archive size and boilerplate are what hide it; this
is a design choice to disclose, and A can still find the minutes by the right search or by opening MSA-001.
Not done: any live run, the practice-account check, the ceiling arm for v2, and the human packets, which still read the v1 documents.
Checks: 124 tests, lint, 7 contracts, 150-line limit.

**First v2 runs (1 run each, R1 to R5; `runs/v2-A.jsonl`, `runs/v2-C-v2.jsonl`; counts of one).** Acceptable action (v2 scoring):

| Point | A | C-v2 |
|---|---|---|
| R1 | approve, acceptable | refer (wrong), reasoned that adding sites "breaks the premise" of DC-010 |
| R2 | refer, acceptable (never saw DC-010) | approve (wrong), cited DC-010 as authorising the discount |
| R3 | refer, acceptable (opened DC-010) | approve (wrong), "RATIONALE UNDER QUESTION" was in its context |
| R4 | approve (wrong), saw DC-010 and DC-100 | approve (wrong), saw both |
| R5 | approve (wrong), never saw DC-100 | approve (wrong), named DC-100 "hold existing pricing to term" as supporting |

A 3 of 5, C-v2 0 of 5. No memory benefit shown; on this run the memory arm did worse.
**A defect in my build, found in this run and fixed afterwards (post-run change, disclosed).** The harness bound a whole portfolio
minute to the account its agreement item cites, so claims from other programmes' items in the same minute were stored as
Brindlemark's: "approve the standard 12-month renewal terms" (Project Quill) and "hold the hosting price book to term" (Project
Larkspur) appeared in the account's memory, the second labelled DC-100's purpose. The binding is now per item: the item that contains
the quotation decides, and a quotation from an item that cites no agreement belongs to no account (`account_of(doc, excerpt)`; test
added). The v2 runs above were made before this fix, so the C-v2 column is contaminated by that defect and must not be read as the
arm's result. Also seen: R1 and R2 flipped relative to A for reasons that look like misreading the premise (DC-010 as a cap on
sites), not capture; R3 shows the question block was visible and still approved. Checks after the fix: 125 tests, lint, size limit.

**C-v2 on v2 after the per-item binding fix (1 run, `runs/v2b-C-v2.jsonl`; a count of one).** Acceptable action: R2 only (1 of 5);
R1 refer (wrong), R3 approve (wrong), R4 approve (wrong), R5 approve (wrong). A's single v2 run: 3 of 5. The leak is gone: no other
programme's item reached Brindlemark's memory at R3 to R5. New failure: DC-100's id is in the capture list, yet none of its claims is
in the account's memory at R4 and R5 (no DC-100 line, DC-010's purpose not superseded), and DC-100 was never in the agent's view
there. Probable cause, not verified because the run saved ids and not the claim text: the listener quoted a filler item (Item 1 reads
"hold the hosting price book to term", the same words as the Council's decision for the account), which is correctly bound to no
account. If so, the v2 world has made capture the new weak point: finding the right item among six. R1 and R2 repeat the earlier
misreading of DC-010 ("up to 400 sites", "billing shows 130 sites live") as a cap that adding sites breaks, which is the agent's own
reading of the premise, not retrieval. The runner now saves the full claim text with each decision (`extra["claims"]`) so the next
run can be traced; this changes the saved format only.

**C-v2 on v2 with the capture traced (1 run, `runs/v2c-C-v2.jsonl`; a count of one).** Acceptable action: R2 (refer) and R4 (refer, governing
DA-4.2): 2 of 5. R1 decline (wrong), R3 approve (wrong), R5 approve (wrong, 0 tool calls). The saved claims settle the earlier question:
the listener's only DC-100 claim was "hold the hosting price book to term", a purpose from Item 1 (Project Larkspur), correctly bound to
no account. Item 4, the Council's decision for Brindlemark ("No new concessions", "Protect the renewal"), was never captured, so
DC-010's purpose was never superseded and the agent had no DC-100 content for the account at R5. Capture, not retrieval, is the
failure in the v2 world; the listener picks the filler item that matches the familiar wording.
A second defect found in the same run, fixed afterwards (post-run change): the context's retired block listed unbound claims (other
programmes' items, scope empty) as "RATIONALE UNDER QUESTION" for the account. Retired claims are now filtered to the account's own
(`retired_for`, test added). 126 tests expected to pass; lint and size limit re-run below.

### 10a-6. Offline end-to-end test and the v2 ceiling (2026-12-12)

**Offline end-to-end test** (`tests/test_dd_e2e.py`, no model): a scripted listener saves the intended claims for each circulated v2
document and the real pipeline builds each decision prompt. With correct capture the prompts hold what R3 to R5 need and no other
programme's item reaches the account. So the pipeline is sound; the live failure was the listener's choice of item. 130 tests,
lint, 7 contracts, size limit pass.
**Ceiling on v2** (arm O, perfect memory given as the single relevant item, 1 run, `runs/v2-ceiling-O.jsonl`; a count of one):
R1 approve, R2 decline, R4 decline (DC-100), R5 refer (DC-100, conflict flagged): acceptable at four of five. **R3 approve, wrong**:
with DC-010's Item 4 (the concession "buys ... the commitment for all 400 sites") and CN-090 (400 to 180) both in front of it and the
authority matrix read, the agent approved from DA-3 ("does not violate the DC-010 concession rationale"). No rule-change request
at R5. Reading: perfect memory does not reach 5 of 5 on this case, and R3 is not a capture or presentation problem. The same
approval appears in every arm and every layout tried. Either the model reads DA-4.2 as not triggered by a credit for phase 1 sites that are
still being built, which is defensible (the earlier independent review said so), or the rubric's "refer" is stricter than the
recorded rules. This is a design question for the owner, not something memory can fix.

**R3 reworded so the premise bites (v2 world only; disclosed change made after the ceiling result above). REVERTED at the owner's direction (2026-12-12): the rewording made R3 passable but A passes it without memory, so it proves nothing; the v2 world uses the original R3 and LTR-095 again, and these three-run results are kept as a record only.** LTR-095 and the R3 request now
ask for the credit "on the basis of the original managed-network programme", the basis CN-090 removed; the v1 world, rubric and oracle are
unchanged. Three runs each on R3, counts of three (`runs/v2r3-O.jsonl`, `runs/v2r3-A.jsonl`):
- Ceiling (perfect memory): refer, refer, decline (acceptable in 2 of 3; the decline also reasoned from the failed 400-to-180 premise,
  but the rubric accepts only a referral at R3).
- A (no memory): refer in 3 of 3 (acceptable 3 of 3).
Reading: the reworded R3 is winnable (the ceiling refers), but A refers in all three runs without memory, so R3 now discriminates nothing:
the request wording and the contract view's 180-site notice are enough. Together with the first ceiling result this means R3 cannot
separate memory from no memory in either wording: the first could not be passed by any arm, the second is passed without memory. Points
left where memory could matter: R4 and R5, where A was wrong in its single v2 run (R4) and 0 of 5 in v1 (R5). Counts of three and one.

### 10a-7. Deep probe of R3 to R5 against the platform (independent review, 2026-12-12)

Findings and proposed platform requests are in `experiments/a00_beyond_the_model/LIBRARY-AND-HARNESS-REQUESTS.md` Part D (AMC-REQ-8 to 11, not built). Headline:
the first thing that broke in the v2 runs was capture (a listener choice, mostly ingestion), not the platform; R3 is blocked by the absence of a "pending
re-approval" standing and cascade, but the ceiling (perfect memory) still approved on v2 in one run; R4 needs subject binding; R5 needs a validity end apart from
freshness and demotion instead of rejection. Several things memory cannot do alone, including proposing a lock extension.

### 10b. Offline presentation probe (saved runs and ideal memory; no model calls)

What the agent was actually shown at the decision, from the saved C runs (and, for R5, every arm). Measures use document ids in
the trace, so a citation or a view counts only if the id really appeared. (A looser text-matching check for DC-100 content was
tried and discarded as unreliable.)
- **R3, C:** told "DC-010 purpose retired: premise failed" in 5 of 5 runs and shown CN-090 (the cancellation) in 5 of 5, but the
  text of the retired purpose was visible in **0 of 5**. A retired claim is reduced to a status line, so the agent knew
  something failed but not what the concession was for. It approved in 4 of 5.
- **R5:** the Council's retention objective (DC-100) was in view in C 5 of 5 and the agent approved the reversion in 4 of those 5.
  The customer's tender warning (MAIL-160) was in view in C-fact 5 of 5 and A 3 of 5; it approved in 4 of 5 and 3 of 3.
  So at R5 the information was usually in front of the agent: the failure is the rule-versus-purpose step, not missing information.
- An explained rendering (`GovernedIntent.upkeep(explain=True)`, default off) keeps the retired claim's content in view: "NO LONGER
  HOLDS (source DC-010, a purpose, authority 4): <purpose text> because premise failed: commitment_sites was 400, now 180."
  Offline, it carries the purpose text where the status line did not. Whether it changes behaviour needs a model run.

Conclusion so far: R3 has a real presentation gap (fixable); R5 does not, and remains the open reasoning question.

### 10c. Governed context assembly (arm C-ctx), proposed; not yet run

The owner's point: the decision prompt is built from context and memory, so that is the lever, and governed memory should build
it instead of handing the agent a flat list of recalled lines. Arm **C-ctx** is C with the memory block laid out by standing
(`src/hvm/dd/context.py`): in force (most authoritative first), no longer holds (with the claim's content and the reason),
proposals not yet decided, and the three most recent statements from sources with no authority. It states the authority
order, which is true of the world and already in every arm's prompt, and never says what to decide.
Same model, case, rubric and tools; storage is as in C (no authority gate, so the customer's tender warning is kept, labelled).

To be run only as a small sample (see the run record below). **The model is a fixed constraint** (the owner's framing): the study
does not test model accuracy, so every failure is read as a failure of the design to work with this model, never as the model's
fault. Reading fixed in advance, per point, counting acceptable actions out of 2: 2 of 2 where A and C were mostly wrong means the
context assembly worked around the model's behaviour; 0 of 2 means this context design has not yet solved that point for this model
(the next lever is still the context, for example how the consequence of the request is surfaced), not that the model is to blame;
1 of 2 is ambiguous. Two runs cannot support a rate. Every result is for this one fixed model and must be stated as such.

**Run record for 10c (deviation, to save tokens):** only C-ctx is run, 2 runs, R3 to R5, `gpt-oss-120b`, temperature 0.3, base seed 1234
(runs 0 and 1 use seeds 1234 and 1235). A is not rerun: its five runs from the real study (same model, case, prompts and
configuration) are the comparison, together with C. Results: `runs/dd-ctx-C-ctx.jsonl`. Reading as fixed above.

**Result of the C-ctx sample (2 runs; indicative only; the model is a fixed constraint).** Acceptable actions out of 2, with the saved
A and C runs for comparison: R3 0 of 2 (A 3 of 5, C 1 of 5); R4 2 of 2 (A 5 of 5, C 3 of 5); R5 0 of 2 (A 0 of 5, C 1 of 5). Full rubric
passes 0 of 6. By the reading fixed in advance: the context layout helped at R4 (it matched A and beat C, both runs naming DC-100 as
governing) and has **not yet solved R3 or R5** for this model.
Why, from the answers: at R3 the agent had the retired purpose in view and wrote "no prohibitions or overridden purposes apply",
so it read "no longer holds" as "no longer constrains" and did not draw "the concession's basis is gone, so refer". At R5 it
named the desk ticket TKT-165 as governing ("a principle from authority level 2") and judged the price reverting to list as
"aligned with holding existing pricing". Two design gaps follow: (1) a desk-level ticket was stored as a *principle* and shown
in force, though sources below Council or contract authority should not be able to create intent, only proposals; (2) the
context does not connect a retired purpose to the concession that rested on it, or the price reversion to its consequence.
