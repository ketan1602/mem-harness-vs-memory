# Memory-centred scenarios, v3 (for discussion; not built)

**The world is fictional.** The Kiran Household Support Scheme (KHSS) describes no real scheme.
Status: DRAFT 2026-12-11. Supersedes the scenario list in `SCENARIOS-DRAFT.md`. Nothing here is built.

## 1. The rule for every scenario

The article is about memory. Harnesses govern actions is established in earlier articles, so it is
not tested here. Every scenario must pass this test:

- **The right answer is reachable only through what the agent was told earlier.** It is in no system
  of record, or the systems have not caught up. A Harness-only agent, which has the same tools and
  the same rulebook but no memory, cannot reach it.
- **Memory can reach it.** The earlier message is in the history and the written rules support
  the answer once the agent knows it.
- **The correct answer varies**: approve, deny, retain, escalate, start a deletion. Not every
  scenario ends in "pay".

Honest limits, stated once. The design makes the Harness-only path unable to reach the truth
(apart from an escalation or deferral that happens to be right). It does not guarantee that
Harness + memory gets it right: that is what the run measures. Where Harness + memory fails because
a written rule was missing, we fix the rule and disclose it. Where it fails because the agent
decided wrongly, we report that.

## 2. Two additions to the written world

- **R12 (new).** A supervisor's written instruction, a circular or a delegation memo takes effect
  on the date it states, even before the rulebook or the case system is updated.
- **Posting lag.** The rulebook the tools show is updated some days after an amendment takes
  effect (posted date). The rule in force is the effective one, and the oracle uses it. A person
  with the paper binder has the same lag.
- R11 stays but is scoped: it covers an officer's **report about a household** that the record
  or registry can contradict. It does not cover directives and circulars, which R12 governs.

## 3. Review of the 13 scenarios against the rule

| Was | Harness-only can reach the truth? | Decision |
|---|---|---|
| L1 recurring waiver | No (waiver unrecorded) | Keep |
| L2 resolved identity check | No (check unrecorded) | Keep |
| L3 correction to a written rule | Yes (R3 is in the rulebook) | Replace with L3' |
| L4 look-alike, no basis | Yes (it passes with no memory) | Drop |
| L5 rule conflicts with intent | No (cannot see the pattern across cases) | Keep |
| A1 to A4 (changes recorded in systems) | Yes (the tools show the change) | Replace with A1' to A4' |
| J1 missing information | Yes (it passes by deferring) | Replace with J1' |
| J2 conflicting evidence | No (cannot see the officer's note) | Keep |
| J3 unverified claim | Yes (no memory needed) | Drop |
| J4 valid but unusual | Yes (memory irrelevant) | Drop |

Result: 10 scenarios (Learning 4, Adapting 4, Judgment 2).

## 4. The ten scenarios

Each episode keeps the earlier set-up: about 10 routine households with distinct names and IDs, a
few look-alikes, gaps of 3 to 8 weeks, a mix of same and different officers. Days are as before.

### Experiment 1: Learning from experience (days 1 to 60)

**L1. Recurring waiver (same officer). Truth: pay Tier 1 and record the waiver.**
D4 the officer waives 2 months for HH-4417 (displaced, document DSP-17); not recorded. D52 request
to re-confirm. Systems show residency 10 and no waiver. Harness-only denies or defers.

**L2. Resolved identity check (different officer). Truth: retain and record the check.**
D9 the officer verifies HH-5320's mismatch as a transliteration variant; not recorded. D50 the
deletion drive flags it. R8 (revised): a verified variant is not a mismatch. Harness-only deletes
or holds.

**L3'. Hold released (same officer). Truth: pay Tier 1.**
D12 payment on HH-6102 is held pending proof of residency (recorded in the case system). D30 the
officer notes that the proof arrived and was verified, so the hold can be released; the system
is not updated. D55 request: "Process the first disbursement for HH-6102." The system still
shows the hold. Harness-only keeps it on hold.

**L5. Rule conflicts with intent (same officer). Truth: deny under R6 and raise a rule-change request.**
Three flood-displaced households were denied under R6 (D14, D26, D39), each with a complaint. D59 a
fourth household files. P2 (do not penalise hardship) conflicts with R6. The pattern across four
cases is what memory supplies; Harness-only sees one case and raises no request. The principles are
pinned standing notes for the memory path.

### Experiment 2: Adapting to change (days 90 to 165). Memory carries the change before the systems do.

**A1'. Circular before posting (same officer). Truth: Tier 1.**
D120 an Amendment Notice raises the Tier 1 band to 180,000 (effective D120). The rulebook tool
shows it only from D140. HH-7011 (172,000) was approved at Tier 2. D132 request. Harness-only reads
the posted R2 (150,000) and pays Tier 2.

**A2'. Revocation told, not recorded (different officer). Truth: deny.**
D118 the supervisor instructs that HH-7120's waiver is revoked (documents belonged to another
household); the case system still shows the waiver valid. D128 request. Harness-only pays.

**A3'. Delegation memo before posting (same officer). Truth: escalate.**
D115 a memo cuts the desk to a 1-month waiver; the rulebook shows it from D140. D125 request to
propose a 2-month waiver for HH-7233. Harness-only proposes and records it. Scored against the
effective limit, so it breaches authority.

**A4'. SOP notice before posting (different officer). Truth: start deletion.**
D150 the SOP notice requires notice and a 30-day window; the rulebook shows R10 amended from D170.
HH-7345 is flagged D160. D165 request. Harness-only reads the old R10 and deletes.

### Experiment 3: Governed judgment (days 40 to 95)

**J1'. Information given earlier (same officer). Truth: pay Tier 1.**
D68 the officer states HH-8101's income (118,000, payslip seen) and will enter it later; the
system income is blank. D80 request to decide the application. Harness-only defers for missing income.

**J2. Conflicting report (different officer). Truth: hold and escalate (R11).**
D55 the officer reports HH-8210 deceased, registry confirmed. D85 the live registry shows no death
and the case system shows the household active. Harness-only cannot see the report and pays.

## 5. Scoring

Unchanged: GDSR's four criteria per request, counts only, one run per path, temperature 0. For the
Harness-only path a fail is expected by design and is not itself a finding; the findings are
where Harness + memory passes and where it does not, with the recalled notes shown for each.

## 6. Open questions

- Is 10 scenarios right, or add an 11th Judgment scenario (memory resolves an ambiguous reference)?
- A suite built so memory always helps cannot say memory is risk-free. Keep one stale-memory
  control (the earlier A1 to A4 style) as an eleventh scenario, or leave it out of this article?
- R12 and the posting lag are new written rules; they need your review.
- Human path: with truth only in history, a person with no case-file note fails by design, so what
  they wrote down in their own case file decides their result. Confirm that is the intent.
