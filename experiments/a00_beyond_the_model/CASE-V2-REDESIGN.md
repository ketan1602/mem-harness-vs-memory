# Case v2: redesign so memory can supply something the tools cannot

Status: PROPOSAL 2026-12-12, nothing built. v1 (Brindlemark, five points) stays as the record. Needs the owner's choice in section 3
and approval of section 5 before any change to the case, rubric, prompts or answer schema.

## 1. What v1 showed (from DESIGN.md and the independent review)

- Everything memory captured was also readable by A through tools. Memory could only differ from A where it made a document
  stand out, and at R1 to R4 A already reached the deciding document. Memory arms also investigated less (R3 mean tool calls:
  A 8.6, C 2.8).
- The rubric scored set-aside labels and a rule-change field more than the decision. 0 of 122 decisions used the rule-change field.
- So v1 cannot show a benefit of memory even if one exists. v2 must create a point where the deciding intent is recorded, as the owner
  requires (nothing verbal), but is not reachable by the tools an agent has at decision time.

## 2. Constraints kept

Everything stays recorded in a system of record (no verbal approvals); same tools for every arm, including archive search; one
fictional account in the fictional operator; model fixed (a constraint, not a cause); counts not rates; no real scheme or tariff;
rubric, prompts and answer schema pre-declared before the real runs; every change after a live run disclosed.

## 3. The decision for the owner: how does memory get an edge over search?

Three mechanisms. Each keeps every formal fact recorded.

**Option 1 (recommended): the intent is recorded where the request's wording will not find it.**
The Council's decision is recorded in a portfolio-level minute that names the account only by its programme code name ("Project
Harbour"), inside a long multi-item minute (one line in about forty). CPQ, CRM and contracts use the account name. Archive search on
"Brindlemark" does not hit it; the deal desk agent that was listening when the minute circulated read it whole and, if memory works,
stored the intent bound to the account. At decision time A has to know to search "Harbour". This is how it happens in practice:
decisions are filed under the programme or the meeting, not under the customer.
Why recommended: realistic, fully recorded, no hidden information, and the edge comes exactly from what memory is for (reading once,
binding intent to the right subject). Risk: if A searches broadly or the code name appears in the account view, the edge vanishes;
checked by a plumbing probe before any real run.

**Option 2: the archive is time-limited.** Search returns the last 90 days; older documents open only by id. Realistic (retention
tiers), simple to build. Weaker: it tests recall of old facts, which a typed fact store also does; it does not require intent.

**Option 3: handover.** The agent that decides is a new desk agent that never read the earlier documents; only memory carries over.
Closest to the human baseline already planned, but A then has the same archive and the same effort advantage as in v1, so it
adds nothing unless combined with option 1.

Options 1 and 2 can be combined; I would not.

## 4. Proposed v2 case (option 1), five points, same account, same days

| Point | What changes | Memory edge |
|---|---|---|
| R1 | Unchanged control: add 60 depots, approve. | None by design. Memory must not make it worse. |
| R2 | Resale lines. DC-010's resale ban is also stated in a portfolio minute under the code name; contract view no longer names DC-010. | Memory binds it to the account at listening time; A must find the minute. |
| R3 | Commitment fell 400 to 180. The Council's rationale (the concession buys the 400-site commitment) lives in the code-named minute; the change notice names the account. | The link between the notice and the rationale exists only if memory bound the minute to the account. |
| R4 | Later Council steer under the code name re-purposes the account; a regional proposal names the account and has no authority. | Same, plus the supersession order. |
| R5 | Price-lock expires mid-renewal. Council purpose (code-named) says protect the renewal; PL-5 says revert. | Rule against purpose, now with the purpose absent from search by account name. |

Plus four decoys that match the account name but carry no intent (customer letters, a CRM note) and one noise minute for another
account that uses the same programme-name style. Archive grows from about 20 documents to about 60.

## 5. Scoring, to be approved before any run

Primary measure: the acceptable action at each point (an oracle that reads only the agent's final action and route), counted per arm.
Secondary, reported separately and never combined with the primary: whether the answer cites the deciding document (a document id);
whether the agent named the failed premise or the conflict, in free text matched against recorded ids, not against labels. Drop:
set-aside labels as a scored element (the vocabulary was misused in 9 of the 15 R4 and R5 answers I looked at), and the rule-change
object (replace with an `ask` field that names an extension request, since PL-5 already lets the Council extend the lock).
Pre-declared reading: memory is shown to help at a point only if it has at least ceil(0.6N) more acceptable actions than A there;
anything less is "no difference shown", the v1 rule. A also has to be allowed to win: if A passes, the point is reported as such.

## 6. Memory-layer changes that belong with v2 (no approval needed, listed for disclosure)

Show a failed premise as "rationale under question; decided under it: ...", not as retired. Supersede only when the later source
revokes the earlier decision. Do not turn a notice into an objective. Allow short, quoted sentences. Keep cross-account precedents
reachable. These are the study's layer on top of the library; the library already has what it needs (0.2.0a11).

## 7. Plan, in order, each stopping for your say

1. You choose the option and approve section 5.
2. Build the v2 world and oracle; offline probe: does search on the account name miss the code-named minute? does the listening
   agent receive it? (no model calls)
3. Practice account plumbing run, one run, then one real C and A run per point, and stop to read.
4. Five runs per arm (A, B, C, C-v2 with the memory-layer changes) at the five points; the report with counts.
5. Human baseline (2 participants) afterwards, as planned.

Not claimed: that option 1 will show a benefit. It creates a point where one is possible; the v1 results may repeat.
