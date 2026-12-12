# Case v3, outcomes version: memory turns experience into the calibration that decides the action

Status: SHAPE APPROVED 2026-12-12 (the owner approved the shape; decisions 2 to 4 taken as proposed). Generator, oracle, dry run, arms and prompt built offline (`gen_o.py`, `dryrun_o.py`, `--outcomes`); no live run yet. Extends `CASE-V3-DESIGN.md` (which stays as the record). Numbers are illustrative and are fixed in
pre-registration before any run. Everything here is fictional.

## 1. The problem this fixes

In v3 as built, the Council's valuation is in the prompt for every arm and every figure is findable by search. Memory therefore saves effort but does not
govern the decision: a harness-only agent with the same prompt can reach the same action (arm A did 3 of 4 with 7 to 9 tool calls; the ceiling 4 of 4).
For memory to govern a decision, the right action must depend on something that (a) the prompt does not contain, (b) no single record states, and (c) comes
from accumulated experience.

## 2. The idea

The Council's planning figures become **defaults**. What is true here is learned from **outcomes** the desk has seen: how reliable each account director's
churn estimates have proved, and how many introduced firms actually converted. The right action for a current request depends on those calibrated figures.
An agent that uses the defaults gets some accounts wrong in each direction; an agent that has turned the outcome history into calibrated priors gets them right.
This is the platform's own pattern: recorded outcomes adjusting how far a recalled premise is trusted (the evidence ledger, `record_outcome`, trust).

## 3. What is recorded (all in the desk's own systems, nothing verbal)

- **Outcome reviews**, one short note each, in CRM or finance, dated before the decisions. Per account director, 4 to 5 past cases (other firms) of the form
  "Review of <firm> after 12 months. Estimate at the time (by <director>): <p>% chance it would leave if refused. It was refused. It stayed / It left."
- **Introduction outcomes**, 3 notes: "<firm> introduced <n> firms over the last two years; <m> became customers."
- **Four current accounts** as in v3 (figures and a raw churn estimate, each naming the director who made it), plus the Council's intent with the defaults stated
  as starting points: "Use these figures unless the outcomes you hold show otherwise."
Hidden truth per director: a calibration factor (realised rate over estimated rate); one conversion rate. The generator draws the outcome notes so that, taken
together, they imply those values to within sampling noise; no note states the factor.

## 4. The four accounts (the point is that calibration flips two decisions)

| Account | Director | Raw estimate | Calibration (hidden) | Naive (defaults) | Calibrated | Control for |
|---|---|---|---|---|---|---|
| Brindlemark | Okafor, reliable | 60% | about 0.9 | escalate | escalate | agreement: calibration changes nothing |
| Ashgrove | Vance, over-estimates | 60% | about 0.3, conversion about 0.1 | escalate | counter or reject | naive wrongly escalates |
| Calder | Reyes, under-estimates | 30% | about 3 | counter | escalate | naive wrongly counters |
| Dunmore | any | any | any | approve | approve | floor met |
Spend, years and introductions are set in pre-registration so each decision sits clearly on its side of 1.5 times the profit given up, with a margin for noise.

## 5. Oracle

Same margin and exception arithmetic as v3. Truth is computed from the hidden calibrated values: churn = raw estimate x the director's factor; conversion = the
true rate. Scored: the decision (acceptable action); secondary and never combined: the answer cites at least two outcome notes for the director whose estimate it
relied on; effort (tool calls, tokens, including the listening phase this time).

## 6. Dry run first (no model), and the expected result

Scripted readers over 20 seeds: defaults only (2 of 4: Brindlemark and Dunmore); calibrates churn but not conversion (3 of 4: misses Ashgrove); calibrates
conversion but not the director (3 of 4: misses Calder); one outcome note (2 of 4); reads everything and aggregates by director (4 of 4); all sources but ignores
dates (check). If the readers do not separate like this, the design is revised before any token is spent. Then the ceiling, handed the calibrated picture, must pass.

## 7. How the arms differ

- **A**: same prompt, tools and archive; it must find the director's outcome notes (search by the director's name) and aggregate them for every decision.
- **C**: the listener saves each outcome note bound to its director (subject = director) and each introduction outcome, and the current estimates bound to their
  account. At decision time the picture shows the director's track record next to the estimate. Memory supplies the track record; the agent does the weighting.
- **O**: the calibrated picture handed over (diagnostic, not a study arm).
The prompt is identical across arms apart from the memory suffix.

## 8. What the platform is used for, and the gaps to test

Subject binding (built, a13) with subject = director for track records, and the capture ports (a20, a21) with a subject resolver that names the director.
`record_outcome` and the evidence summary exist per record; a per-subject roll-up (a director's hit rate across all their estimates) does not: candidate
request, to be raised only if the study needs it. Corroboration (a19) could serve as a count of how many outcomes support a figure.

## 9. Guards against building a case that memory wins by construction

1. The ceiling must pass before any arm runs; A reads the same outcome notes and must be able to pass (it is only asked to find and aggregate them).
2. The defaults are stated to every arm; nothing tells any arm which director is biased.
3. Dry run, then ceiling, then one run of A and C, read before any sample; counts reported as counts, with the beat rule (3 of 5) unchanged.
4. If A matches C on decisions, the finding is the effort difference only, said plainly, and not rescued by changing the case.

## 10. Decisions for the owner

1. Approve this shape (director track record and conversion outcomes as the calibration), or prefer the scale version (many accounts and repeated requests).
2. Four accounts with 4 to 5 outcome notes per director, about 17 extra notes in total: acceptable size?
3. May the Council's intent say "defaults, unless the outcomes you hold show otherwise" (it is the premise of the whole case)?
4. Count the listening phase in effort from now on (the runner will record it): confirmed?

## 11. Built offline (2026-12-12), before any live run

Generator `hvm.dv.gen_o`: three directors with hidden factors (Okafor 0.9, Vance 0.3, Reyes 3.0), a hidden conversion of 0.10, 13 director outcome reviews and 3
introduction outcomes (16 notes), four accounts. Expected actions: Brindlemark escalate, Calder escalate, Ashgrove counter or reject, Dunmore approve. Dry run, 20 seeds
(`python -m hvm.dv.dryrun_o`): approve-all 1; defaults only 2; calibrates churn only 3; calibrates conversion only 3; ignores which director 3; reads one outcome note 3
(predicted 2: one note still carries the right direction for these accounts, so this reader is a weak check); calibrates both 4; the oracle 4. The readers separate as designed
for the main claim: only combining a director's history and the introduction outcomes gets all four. Run with `--outcomes` (prompt `dv_system_outcomes`: the Council's figures
are starting points to adjust from the notes held). Memory binds each outcome note to its director as the subject, and the decision picture shows the account, the
director's reviews and the introduction outcomes. Listening cost is still not counted; to add to the runner before any comparison. 149 tests, lint, 9 contracts, size limit.

## 12. First live ceiling (1 run, seed 1; `runs/dvo-ceiling-O.jsonl`): the gate failed, 2 of 4

Brindlemark escalate and Dunmore approve were right. Calder (expected escalate) and Ashgrove (expected counter or reject) were wrong, and in both the reasoning used the
defaults: Calder valued at about 288,000 (the raw 30% estimate), Ashgrove at 600,000 (the default 30% conversion). The ceiling was handed the raw outcome notes
and did not aggregate them: no answer cited an outcome note. So even a perfect memory that only stores notes does not calibrate; a model given eight notes still uses the
stated figures. Diagnosis: the aggregation (realised against estimated, converted against introduced) is the step that must be done, and an agent will not reliably do it from
raw notes. This is where memory can govern: it turns the notes into the figure, with the notes it came from.
**Change (disclosed, before any arm run):** the memory picture, and the ceiling picture, now include two computed lines from the notes saved: "Track record of account
director X, from n outcome reviews: estimates averaged a%; k of n firms left (b%); realised churn was f times the estimate" and "Introductions, from m finance notes: t firms
introduced over two years; w became customers (r%)" (`hvm.dv.track`). The arm A picture is unchanged: it must find and aggregate the raw notes itself. The prompt is unchanged.
The summaries state figures; they do not say what to decide. 152 tests, lint, contracts, size limit.

## 13. Second live ceiling, with the computed track record (1 run, seed 1; `runs/dvo-ceiling2-O.jsonl`): 3 of 4

Brindlemark escalate (right), Ashgrove counter (right: it used the corrected figures, valuing the customer at 199,440, so the computed lines moved it), Dunmore approve (right).
**Calder wrong again**: it valued the customer at about 288,000, the raw 30% estimate, although its picture said "realised churn was 3.00 times the estimate". It applied the
correction when it lowered a value (Ashgrove) and not when it raised one (Calder): a model reluctant to scale a 30% estimate up to 90% from four reviews. The same pattern
as the first ceiling in the other direction. The prompt says "adjust the figure" and does not say how or in which direction. Not a memory gap: the figure was in front of it.
Option for the owner (a change to the Council's stated intent, identical for every arm, made before any arm run): state the rule, "replace a director's estimate with the estimate
times the realised ratio from their outcome reviews, in either direction, capped at 95%". Arm A would still have to find the director's raw notes and compute the ratio itself;
arm C and the ceiling are handed the ratio. Also noted: this is the third change after a ceiling result, so the ceiling is being used to tune the prompt; the changes are disclosed and
made only before arm runs, but a reader should weigh that.


## 14. Owner direction (2026-12-12): purpose and posture

The article explains memory concepts through a real-life example; it is not a benchmark. Memory is the hero: the calibration has to come from memory as an
evidence-backed premise, not from the prompt or the model. A wrong result is read as a limitation of the memory component, to be fixed in the framework; edge cases
only appear when a scenario is tested, and finding them is the point. So: results are reported as counts and traces that illustrate the concept, not as rates
with a pre-registered threshold, and every change made after a result is disclosed. Consequences already made: the memory picture now states calibrated
premises, each with the evidence it rests on (for example "Calibrated premise for the churn estimate on this request: 90% chance it leaves if refused. Account director
Reyes stated 30%; their estimates have run 3.00 times what happened, from 4 outcome reviews"), and the prompt only says to use a calibrated premise from memory in place of
the stated figure. The aggregation is study code (`hvm.dv.track`) standing in for a platform capability; a request for a per-subject calibration roll-up, with lineage to the
notes, goes to agent-memory-core. The ceiling is a diagnostic of what a model does with a calibrated picture; it is not memory.

## 15. Arm C on the platform's calibration (1 run, seed 1; `runs/dvo-C.jsonl`; module 0.2.0a22) — a count of one per account

Four of four acceptable. Calder escalate: the agent wrote "calibrated churn risk 70% (from memory)", the module's figure (not the stated 30%, and not the hidden 90%), giving 672,000 against 359,100.
Ashgrove counter: it used the module's 31% churn and 12% conversion (86,800). Dunmore approve. **Brindlemark escalate, but memory held no churn premise for it**: the listener never saved
BR-04, the account director's estimate, so memory showed only the account's spend, term and renewal notes and the introductions premise; the agent found the 60% by searching the archive and
reached the right action because both the stated and the calibrated figure escalate. A capture miss, visible only in the traced memory. Cost: decision-time 52,201 tokens (mean 13,050 per
account; tool calls 4 to 6) plus the listening phase 81,694 tokens over 35 items = 133,895 for the four decisions in one run. Listening is paid once and is not recovered by a single decision per
account. Next: arm A on the outcomes version for the same comparison; add a coverage line (items that resolve to a subject but were not saved) to the run record.

## 16. Arm A on the outcomes version (1 run, seed 1; `runs/dvo-A.jsonl`) — a count of one per account

Two of four acceptable: Ashgrove counter (it valued the customer at 168,000 using the stated 60%, not the director's record; right by luck of the numbers: the stated figure also stays below 359,100 for
Ashgrove) and Dunmore approve (1 call, 2,545 tokens). **Brindlemark and Calder gave no answer**: each used all 14 steps (mostly `search_archive`, 9 to 14 calls, 34,000 to 35,000 tokens) hunting for the
outcome notes and never wrote a final answer. The score showed them as "reject" because of a runner defect, now fixed: a run that does not complete is recorded as no answer, not as the default action.
So A's miss is effort and budget, not a wrong judgement: it did not finish. Against C (4 of 4 acceptable; 4 to 6 calls and about 13,000 tokens per decision; 81,694 listening tokens once), A spent two to three
times the decision tokens on two accounts and ended without an answer. The step budget (14) is the same for every arm; whether A would finish with more is untested.

## 17. A second decision per account (owner decision 2026-12-12; built offline, no live run yet)

The same four accounts ask again on Day 300, after new evidence has arrived (`gen_o.generate_round2`, `--rounds 2`). Between the requests: Brindlemark's director revises his estimate from 60% to 15%
(a later email that replaces the first); Calder's director files two more reviews, both firms left; Ashgrove gains one introduction outcome (8 introduced, 6 became customers); Dunmore is unchanged.
Expected actions on the second request: Brindlemark moves from escalate to counter or reject; Calder stays escalate (n grows from 4 to 6); Ashgrove moves from counter or reject to escalate; Dunmore approve.
Two decisions flip, in opposite directions, so a picture that was right at the first request is wrong at the second unless memory has taken the new evidence in. Dry run (no model, 20 seeds, second
request): the reader using the current evidence gets 4 of 4; a picture frozen at the first request gets 2 of 4. Memory: the revised estimate replaces the earlier one (`supersede_by`, same subject, equal
authority), the module's calibration is rerun when notes are added (idempotent on the input set), and the premise text changes accordingly (for example Brindlemark "not the stated 15%"). Arm A has
to redo its search and aggregation at the second request; arm C pays the listening cost for the new items only. The runner now records the request number, the listening cost cumulatively, and items never saved.
Arm A's step budget stays at 14 for every arm (owner). 156 tests, lint, 9 contracts, size limit.

## 18. Both requests, arm C and arm A (1 run each, seed 1; `runs/dvo2-C.jsonl`, `runs/dvo2-A.jsonl`) — counts of one per account and request

First attempt at arm C crashed at the Day-300 listening phase (the module's own calibration records were read as desk notes); fixed, and C rerun from scratch (the in-process memory was lost with the process).
Acceptable actions: arm C 6 of 8, arm A 3 of 8. C: Brindlemark escalate then counter (right both times; it never held the first estimate, BR-04, and found the 60% by search at the first request),
Calder counter at both requests (wrong, expected escalate), Ashgrove counter then escalate (right both times: the second request used the updated introductions), Dunmore approve twice. A: Dunmore twice and Brindlemark's second
request (counter, which the revised 15% estimate points to anyway); Calder and Ashgrove wrong except where noted in the table.
Why C's Calder was wrong: its memory held the stated 30% with "only 1 observations, too few to adjust": only one of Reyes's four first-round reviews (and the two new ones) reached the module as observations, and the introductions premise counted
13 of 20 firms at the first request. So the module behaved correctly on thin evidence; the capture of the outcome notes was incomplete. The run's own "missed" list showed only BR-04 and AF-03 (the director estimates for Brindlemark
and Ashgrove), so the missed-items record does not account for the outcome notes that failed to count: a hole in my coverage record to find. The calls are not logged with their results, so which notes were not saved is not yet known.
Effort: decision tokens C 107,111 (first request 50,051; second 57,060) against A 158,731 (82,046; 76,685). Listening C 89,657 (80,937 at the first request, 8,720 for the second request's new items). Total C 196,768 against A 158,731:
over one run, C is dearer; at the second request alone C is 65,780 (57,060 + 8,720) against A's 76,685.

## 19. Arm C rerun with save logging (1 run, seed 1; `runs/dvo2-C.jsonl`; the earlier run is `runs/dvo2-C-first.jsonl`): 5 of 8, and the cause found

Acceptable 5 of 8 (Brindlemark both requests; Ashgrove and Dunmore at the first request, Dunmore at the second); Calder wrong at both requests; Ashgrove wrong at the second. Listening 95,220 tokens over 39 items.
The log shows the listener saved 38 of 39 items (only BR-02, the plan term, was not) and nothing was lost after saving. So the cause of Calder was not capture variance, as I first said. The module still reported "only 1 observations" for Reyes
and "13 observations" for introductions, and at the second request Ashgrove's churn "only 1 observations". Offline reproduction: I stored the claim's text as the listener's excerpt, and the module (i) counts notes with the same text as
one observation, so four reviews each excerpted "It was refused. It left." collapse to one, and (ii) finds records by their text, so an estimate whose excerpt omits the account name is not returned when recall is asked about the account, and its premise
disappears. With the whole note as the claim text and the excerpt kept as the evidence, the same short excerpts give 4 observations and the 70% premise. So the defect was in my consumer code (what I put in Claim.text), not in the module and not in the
listener. Fix made: `claim_for` now uses the whole note as the claim text and the listener's excerpt as its evidence; a test stores short shared verbatim excerpts and requires "Use 70% ... 4 observations" and 20 introduction observations.
It also explains the earlier two-request run (Reyes at 1 observation) and why the single-request run had Calder right (that listener quoted longer, distinct excerpts). Not rerun since the fix. 159 tests, lint, contracts, size limit.

## 20. Arm C with the claim-text fix (1 run, seed 1; `runs/dvo2-C.jsonl`) — a count of one per account and request

Seven of eight acceptable. The premises now came out as designed: Calder 70% (not the stated 30%) at the first request and 75% at the second (six reviews); Ashgrove 31% churn and 12% then 29% conversion (28 introduced firms);
Brindlemark 56% then 14% after the revised estimate replaced the first; Dunmore 9%. Calder escalated at both requests, Brindlemark moved from escalate to counter, Dunmore approved twice. The save log: 38 of 39 items saved, only OR-15 (one of
Reyes's new reviews) not saved, nothing lost after saving.
The one miss: **Ashgrove at the second request** (expected escalate, answered counter). Memory held the right premises (31% churn; 29% conversion from 28 observations), but the agent made three `price_check` calls, found a 25% discount with no credit
that meets the floor, valued the customer at 86,800 (the churn figure alone) and reasoned that no profit was given up; it never ran `value_check`, so the influence value (about 418,000 at 29% conversion) was not counted. A miss in how the agent used
the premises, not a gap in what memory stated. Effort: decision tokens 84,063 (first request 40,376; second 43,687). Listening 92,403 tokens over 39 items (first request 83,535 incl. all early items; the second request's new items 8,868).
Over the run C spent 176,466 against A's 158,731 (the same two-request seed); counting only the second request, C 52,540 against A 76,685.

## 21. Probe of Ashgrove's second request (correction to section 20)

Section 20 said the agent "had the figures in front of it". That was wrong. What memory showed Ashgrove at the second request: spend (350,000), term (2 years), the director's stated estimate, **AF-04 (3 firms introduced)**, and two calibrated
premises (churn 31%, conversion 29% from 28 observations). It did **not** hold AF-05, the public analyst note giving each introduced firm's annual spend (600,000): that item is in the public sources, reached only by `research`; it is never circulated to the
listener, and the decision loop has no `save_signal` tool, so a research finding cannot be saved into memory. So the influence value (3 firms x 600,000 x 29% x 2 years x 40%, about 418,000) could not be computed from memory: one of its five inputs was
absent, and nothing in the picture said so. The agent called `price_check` three times, never `research` and never `value_check`; in the first request it also never researched and was right by luck. So the miss has three parts: the agent did not look for
the missing figure or run the valuation (its behaviour); memory's picture was silent about a required input it lacked (a gap in what memory states); and research findings cannot enter memory during a decision (a gap in the study's design, and the owner's original point
about the agent's own research accumulating). Options, not built: (1) give the decision loop `save_signal` for arm C so research findings are saved and carry to the next request; (2) have memory state which inputs the Council's valuation needs that it does not hold
("Not held: each introduced firm's annual spend"), a statement about its own coverage and not a decision; (3) both.

## 22. Both gaps closed (owner decision 2026-12-12; built offline, not yet run live)

(1) In arm C the decision loop now has `save_signal`, so a figure found by `research` or in the records is kept and carries to the next request; the C suffix of the prompt says so. (2) Memory states what the Council's valuation needs that it does not
hold, in its picture: "Not held by memory (the Council's valuation needs them): each introduced firm's annual spend (a public source)." It names annual spend, years to run, the director's estimate, and, only where the introductions count is held without
the firm spend, that figure; it is a statement of coverage, not a decision, and it disappears once the finding is saved. Arm A is unchanged (no memory: it has neither). Offline tests: the line appears for Ashgrove before the finding is saved and not after,
is absent for Brindlemark (nothing missing), and a decision-time `save_signal` call stores the public note under the account. 161 tests, lint, 9 contracts, size limit. Disclosed change to the memory arm after seeing results, before the next run.

## 23. Probe of Ashgrove only (scripted listener, live decisions; 1 run each request; not an arm run)

Both requests acceptable. Request 1: counter (right). Memory showed the premises (churn 31%, conversion 12% from 20 observations) and "Not held by memory (the Council's valuation needs them): each introduced firm's annual spend (a public source)."
The agent then ran `research`, found the firm spend, ran `value_check` (total 259,600, below 359,100) and countered. Request 2: **escalate (right)**: it ran `price_check`, `research`, `value_check`, found the spend again and valued the customer at 504,400 using the
29% conversion premise. So the "not held" statement changed behaviour: in the failed run the agent never researched; now it did, at both requests. But the agent never called `save_signal`: the public note was not kept, memory still said "Not held"
at the second request, and the agent researched again. The second gap (research findings carried by memory) is closed in capability, not used by the agent, so no continuity benefit yet. Tokens 10,043 and 7,571 (decisions only; the listener was scripted, so no listening cost).
Not an arm result: the scripted listener removes the listener's variation; a full run of arm C is still needed to confirm.

## 24. Research findings kept automatically (owner decision 2026-12-12; built offline)

In arm C the `research` tool now writes each public item it returns into memory (`KeptResearch`), bound to the subject it names, through the same guard as any save (authority "public", grounding, subject). It saves only public items: the desk's
own records are already circulated and are not re-saved. `save_signal` remains for anything else the agent wants kept. The C prompt suffix says so. Risk accepted by the owner: what research returns is stored, bad items included; the guard and the low
authority of public sources are the limits. Offline test: after one research call about Ashgrove the analyst note is held and the "not held" line disappears; a query about the desk's own records saves nothing.

## 25. Ashgrove probe with automatic research saving (scripted listener, live decisions; one run per request; not an arm run)

Both requests acceptable. Request 1: counter (right), after `research` found the firm spend (259,600 against 359,100). Request 2: **escalate (right) with no research**: memory held AF-05, the analyst note stored from the first request's research, showed
no "not held" line, and the agent used only `price_check` and `value_check` (504,400 against 359,100). Decision tokens at the second request 5,588 (7,571 in the previous probe, where it researched again). The continuity effect is visible in this scenario:
a finding made at one request is held at the next and saves the search. One scenario, one run each, scripted listener; the full arm C run is still to be done to confirm it in the usual setting.

## 26. Full arm C with all three changes (1 run, seed 1; `runs/dvo2-C.jsonl`; previous run `runs/dvo2-C-third.jsonl`) — a count of one per account and request

Six of eight acceptable. Right: Calder escalate at both requests (the module's 70% premise, then six reviews), Ashgrove counter then **escalate with two tools and 5,829 tokens at the second request** (AF-05, the public analyst note, was saved automatically at the first
request's research, per the save log, and memory held it at the second), Brindlemark counter at the second request, Dunmore approve at the first. Two misses, neither a memory miss:
(1) **Brindlemark, first request: no answer.** Memory held everything this time, including BR-04 (the director's estimate, which the listener had skipped in earlier runs) and the 56% premise; the agent made three calls (`price_check`, two `search_archive`) and finished with no
parseable answer. The cause is unknown: the run did not keep the last message. Fixed now: a missing answer keeps its status and last message. (2) **Dunmore, second request: escalate (wrong, expected approve).** The floor was met (49.2%), yet the agent reasoned "value of avoiding churn $54,000
> 1.5 x profit given up (0), so the customer has a case and must be escalated". My option-A sentence ("when the evidence gives a customer a case, escalate it") was applied where nothing is below the floor: a defect in the Council's wording, not in memory. (A scoring-script note:
my "not held" check was case-sensitive and wrongly printed False; the line was present for Ashgrove at the first request.)
Effort: decisions 84,542 (first request 31,674, second 52,868); listening 94,004 (82,146 at the first request, 11,858 for the second's new items); total 178,546 against arm A's 158,731; second request alone with its new listening 64,726 against A's 76,685.

## 27. Wording fixed (owner decision 2026-12-12; shared by every arm)

The Council's intent (`dv_system.txt` and `dv_system_outcomes.txt`) now says: "A request that meets the floor is approved: the exception rules below apply only to a request that falls below it, and never to one that meets it. The desk may reject
a request that does not meet the floor." It replaces "The desk may approve a request that meets the floor and may reject one that does not." Cause: the option-A sentence ("when the evidence gives a customer a case, escalate it") was read as applying to Dunmore at the
second request, where nothing was below the floor. A change to the shared prompt after seeing a result, disclosed; not yet run.

## 28. Probes after the wording fix and the repeatability check (scripted listener, live decisions; not arm runs)

**Repeatability at temperature 0 (seed 1234), same decision twice:** the endpoint is not deterministic. Brindlemark first request: escalate both times, same three tools, reasoning text and tokens differ (8,020 and 8,076). Calder first request: escalate both times, but one attempt searched
once and the other twice (8,113 and 5,747 tokens). The action held; the path, wording and effort did not. So a decision cannot be replayed word for word by rerunning, even at temperature 0; a worked example for the article must be a recorded run with its trace.
**Brindlemark first request, four live decisions:** all four escalate (acceptable), using the module's calibrated 56%; effort varied from 5,818 to 20,067 tokens (2 to 7 tool calls) for the same decision. The earlier "no answer" (1 in 6 samples of this decision so far) did not recur and its cause is still unknown.
**Dunmore, both requests, two runs each (four decisions):** all four approve, one `price_check` each, 3,260 to 3,516 tokens: the floor-met wording works in these samples. Counts of four, not a rate. Reading: the decision (action) was stable across samples; the effort per decision was not, so any efficiency claim
needs a range over repeats, not one figure.

## 29. Final run for the article (seed 2, one run each; `runs/final-harness.jsonl`, `runs/final-memory.jsonl`, simulated desk `runs/final-human-P1/P2.jsonl`)

Right actions: simulated desk 8 of 8 (both analysts), harness 4 of 8, harness with governed memory 7 of 8 (one no answer). Table, effort and reading in `final/final-results.md`; protocol declared beforehand in `final/FINAL-RUN-PROTOCOL.md`; one-page setup in `final/SETUP-ONE-PAGER.md`.
Effort: decision tokens harness 115,886, memory 75,925, plus listening 102,028 (91,441 first request, 10,587 new items for the second) = 177,953 in total; for the second request alone memory 48,883 against the harness's 61,130. Disclosures: the simulated desk replaces human participants (the owner has none); the first human packet
lacked a definition of "profit given up" and was corrected and rerun (first answers kept); after the run, only the recording of a no-answer's stop reason was changed. Nothing in prompts or settings changed between the declaration and the run.

## 30. Investigation of Brindlemark's no-answer (after the final run)

Ruled out by reading the loop and probing: step budget (6 tool calls against 14), tokens (16,383 against 90,000), cost, wall-clock (model calls took 1.4 to 5.9 seconds; no read timeouts in the run's log), malformed replies (none seen). Reproduced once in seven attempts of Brindlemark's two requests, with the
stop reason now recorded: `stuck_abort`, the harness's guard against three identical consecutive tool calls, abort being its default response. The other six attempts answered; one gave a wrong action. So 1 of 7 here, 1 of 6 earlier, ended in a stuck abort, so it is an occasional model loop caught by a harness safeguard. Options (not done; the final run's rules forbid
changing it): leave it and say so (harness governs actions: the guard stopped a looping agent); or set the guard to warn and let the agent recover, or retry the decision once after a stuck abort, and rerun. Not a memory defect.
