# Change requests from Article 00 (the deal-desk case study)

Status: BUILT 2026-12-12 in agent-memory-core 0.2.0a8 to a10 (REQ-1, 3, 4a, 4b, 7 in a8; REQ-5 in a9; REQ-2 in a10) and agent-harness-core 3.2.0 (HARN-REQ-1).
The study's governed layer was rebuilt on them (`DESIGN.md` 10a-2). Original proposal text follows. New candidate: keep the original authority when a revalidation refreshes a record. Evidence is in `DESIGN.md` sections 10, 10a, 10b and 10c and in `runs/dd-*.jsonl`.
Framework process: revisions are proposed by the article, approved by the owner, one version bump each.

Rules each request keeps: additive and backward compatible; no domain or aihub code in the platform; files at most 150
lines; layer direction enforced by import-linter; every request ships with the test named under it and a conformance case
where it touches a port.

## What the study found, in one paragraph

Governed memory in the study (`hvm.dd.governed`, built on `agent-memory-core`) captured the Council's purposes, tied them to
premises, retired them when a premise failed, and recalled them with authority. To do that the study had to work around the
library in seven places. The gaps below are generic: any consumer that governs intent, not only decisions, would hit them.

---

## Part A. Platform requests (`agent-memory-core`)

### AMC-REQ-1. Injectable write validator and an authority policy for who may write which kind  (roadmap M2: write validation)
- **Gap.** `wiring/compose.py` composes one hard-coded `PatternWriteValidator`; a consumer cannot add a validator. Nothing
  says that only sources at or above some authority may create certain kinds of memory.
- **Need.** `build_platform(..., write_validators=[...])` (a chain; the pattern validator stays the default), and an
  `AuthorityPolicy` port: `minimum_authority(memory_type, kind) -> int`, plus an `authority_of(provenance) -> int` supplied
  by the consumer. A write below the minimum is rejected with `WriteRejected` and an audited reason.
- **Why (evidence).** In the C-ctx sample a desk ticket (authority 2) was stored as a *principle* and shown in force; the agent
  named it the governing source at R5. `DESIGN.md` 10c.
- **Test.** With a policy requiring authority 3 for kind `principle`, writing it from an authority-2 source raises
  `WriteRejected`; writing kind `proposal` from authority 1 succeeds; authority 4 succeeds; the rejection is in the audit log.

### AMC-REQ-3. Authority-aware supersession across records  (roadmap M2: correction and contradiction policies; article 05)
- **Gap.** `supersede` makes a new version of the same record. Replacing one record by another is done by hand with
  `transition(..., DEPRECATED)`, with no link and no authority check.
- **Need.** `supersede_by(caller, old_id, new_id, reason)`: moves `old` to DEPRECATED, records `superseded_by` in lineage, and
  refuses (`SupersessionDenied`) when the new record's authority is lower than the old one's, using the REQ-1 authority scale.
- **Why.** At R4 a later, lower-authority regional proposal must not displace the Council's decision; the study re-implemented
  this in `GovernedIntent._supersede`.
- **Test.** An authority-4 record supersedes an authority-4 record (allowed, linked); an authority-1 record cannot supersede an
  authority-4 one (denied, nothing changes); the old record stays readable for audit and is out of default recall.

### AMC-REQ-4a. Named premise bindings  (extends M2 policy binding)
- **Gap.** `valid_under` binds a record to *policy* versions. A premise such as "the commitment is 400 sites" is not a policy; the
  study registered premises as fake policy names through a `PolicyVersions` provider.
- **Need.** `MemoryRecord.depends_on` (premise key to the value it was formed under) and a `PremiseVersions` port beside
  `PolicyVersions`; stale-on-change and the invalidator generalised to premises. `valid_under` keeps working unchanged.
- **Test.** A record bound to `commitment_sites=400` leaves default recall the moment the provider reports 180, and the
  invalidator moves it to COLD with the reason "premise commitment_sites changed 400 to 180".

### AMC-REQ-4b. List retired records with reason and content  (roadmap M6: full recall explainability, pulled forward)
- **Gap.** A retired record keeps its content, but nothing returns "retired, because" with it. The study tracked reasons in the
  consumer (`GovernedIntent.retired`).
- **Need.** `list_retired(caller, scope, since=None)` returning the record, the transition reason and when it was retired,
  readable under the same scope rules as `get`.
- **Why.** At R3 the agent saw only "DC-010 purpose retired" without the purpose; it read that as "nothing blocks this".
- **Test.** After a premise-driven retirement and a supersession, `list_retired` returns both with their reasons and content;
  a caller outside the scope gets nothing.

### AMC-REQ-5. Revalidation provenance should reflect what was checked  (M2/M3; **reverses a documented design: owner decision**)
- **Gap.** `Revalidation._provenance` sets `source_type="verified_fact"` for every confirmation. The roadmap specifies this
  ("confirmed: refreshed as a new version, provenance `verified_fact`"). A confirmation that only says "same rulebook version" is
  therefore recorded as a verified fact.
- **Need.** `RevalidationVerdict.verified: bool = True` (default keeps today's behaviour). When a revalidator sets it False the new
  version keeps the original premise and records `transformation="revalidation"` and the `evidence_ref`.
- **Test.** A confirmation with `verified=False` does not produce a `verified_fact` premise; with the default it does.
- **Owner decision needed:** whether the default should change.

### AMC-REQ-7. Freshness policy by memory type through composition  (completes delivered M2 freshness)
- **Gap.** `ConfiguredFreshnessPolicy` supports overrides by source type, memory type and data class, but `build_platform` builds
  it only from `AMC_FRESHNESS_DEFAULT_DAYS`. The study set explicit expiry on every write to work around it.
- **Need.** `build_platform(..., freshness=ConfiguredFreshnessPolicy(...))` (and env support for a type override table).
- **Test.** A record of memory type `intent` expires at its override window while other types use the default.

### AMC-REQ-2. Grounded evidence on a record  (not on the roadmap; adjacent to M3 semantic facts; optional)
- **Gap.** A claim's source and quoted excerpt are not checked. The study checked in its own write tool that the excerpt is in
  the source document.
- **Need (optional).** A `SourceResolver` port (`excerpt_in_source(source_ref, excerpt) -> bool`, consumer-supplied) and a
  provenance field `evidence_excerpt`; a write whose excerpt does not resolve is rejected as `InvalidProvenance`.
- **Test.** A write with an excerpt not present in its source is rejected; with a present excerpt it succeeds; no resolver
  configured keeps today's behaviour.
- **Owner decision:** include in the platform, or leave with the consumer.

---

## Part B. Harness request (`agent-harness-core`, kernel memory layer)

### HARN-REQ-1. Build the memory part of the prompt from governed recall, by standing  (belongs to the harness: working memory is the harness's)
- **Gap.** The kernel's memory layer presents memory as a flat block of untrusted data. Governed recall carries state, authority
  and retirement reasons, and the study showed the layout changes outcomes (R4: 2 of 2 acceptable with the layout, against 3 of 5
  with a flat list).
- **Need.** A layout option in the memory layer that takes structured recall (from AMC-REQ-3, 4b) and renders sections: in force
  (most authoritative first), no longer holds (with content and reason), proposals not yet decided, statements from sources with
  no authority (capped). It states the authority order and never states what to decide. Still wrapped as untrusted data.
- **Reference.** `src/hvm/dd/context.py` in the study is a working version.
- **Test.** For a fixed set of records the rendered block orders by authority, keeps retired content and reason, and never
  places a proposal in the in-force section.

---

## Part C. Stays in the study (`mem-harness-vs-memory`)

Domain-specific, so not in the platform or the harness:
- The authority scale values (Council 4, contracts 3, desk 2, account and regional directors 1, customer 0), mapped by the study.
- The claim vocabulary and its meaning (purpose, prohibition, objective, principle, proposal) as used for the deal desk.
- The Telco revalidator: excerpt in the source document, the term, and the `commitment_sites` premise.
- The case (documents, systems, requests), the rubric and oracle, prompts, scoring, the report, the human path, and the arms.
- The decision to order the in-force list a particular way for the study's prompt (the layout code is a reference only).

## Order proposed

1. AMC-REQ-1, 3 and 7 first: they sit squarely in M2 and unblock the study's v2.
2. AMC-REQ-4a and 4b next.
3. HARN-REQ-1 once 3 and 4b exist.
4. AMC-REQ-5 and AMC-REQ-2 after the owner's decisions.

## Not claimed

These are the right mechanisms in principle. The study's evidence is a pilot: one fixed model, one case, and a two-run sample for
the layout. Their value will be judged by v2's results, not assumed.

---

## Part D. Further candidates from the R3 to R5 deep probe (2026-12-12, PROPOSED, not built, not tested)

Source: an independent read-only review of R3, R4 and R5 against agent-memory-core 0.2.0a11, with my spot checks (marked). Counts rest on 1 to 3 runs.
Do not read these as proven: none has been built, and an earlier version of the same idea (the "RATIONALE UNDER QUESTION" block) did not move R3.

- **AMC-REQ-8. A standing between in force and retired: pending re-approval, with cascade (R3).** Today a failed premise ends in DEPRECATED, the same
  as a correction (`learning/revalidation.py:61-63`), and invalidation looks only at the record's own `depends_on`. Need: `on_premise_change(..., hold=True,
  cascade=True)` keeps the record COLD with `reapproval_authority` set from the original record, gives the same standing to records derived from it, and
  `list_retired` returns `standing="pending_reapproval"`. Test: a grant derived from a purpose; premise 400 to 180; both listed as pending with authority 4,
  neither DEPRECATED; `supersede_by` from an authority-3 record is denied.
- **AMC-REQ-9. Subject binding (R4, R5).** `Scope` is tenant, agent and user only; `list` and `search` cannot filter by what a record is about, so the study
  writes the account into the content string. Need: `MemoryRecord.subject`, `list(subject=)` and `search(subject=)`, a `SubjectResolver` port checked at write,
  `supersede_by` refusing when subjects differ or are missing, and a health metric for a source that resolves to subject S with no record for S. Test: an
  excerpt from an item that cites no agreement gets subject None; `supersede_by` across subjects is denied.
- **AMC-REQ-10. Validity end separate from freshness (R5).** `expires_at` means stale, so a price-lock's end is stored as forgetting and the revalidator retires it
  at term end (`governed.py:69-70`). Need: `valid_until` (ACTIVE until then, never stale because of it) and `list(ends_before=)`. Test: at Day 179 the record is
  recalled and `ends_before=200` returns it.
- **AMC-REQ-11. Demote instead of reject below the authority minimum (R5).** A write below the minimum raises `WriteRejected` (`store/_validate.py:40-45`; I
  checked). Need an `AuthorityPolicy` mode `below_minimum="demote"` keeping the write as CANDIDATE, marked below authority, never ACTIVE. Possible cause of
  MAIL-160 and TKT-165 missing from C-v2's memory: they were absent in the v2c run at R5 (checked), but that the gate rejected them is inferred, not seen.
- **AMC-REQ-5 follow-up, already listed.** Revalidation still stamps `authority="system"` (`learning/revalidation.py:78`; checked): keep the original authority.

**Harness or ingestion, not the platform:** splitting multi-item minutes and choosing the item the listener quotes (the roadmap puts ingestion in aihub-knowledge);
a fourth standing in the harness layout; joining DA-4.2 and PL-5, which are never circulated. **Consumer domain:** the claim vocabulary has no fact, decision or
event kind; the authority values. **Memory alone cannot:** decide that a request falls under DA-4.2, judge that a reversion defeats "protect the renewal", propose an
extension (`proposed_rule_change` was empty in every decision in every arm, ceiling included), or pick the right item in a portfolio minute.

---

## Part E. What case v3 needs from agent-memory-core (2026-12-12, PROPOSED, not built)

Case v3 (`CASE-V3-DESIGN.md`) has the agent build a picture of each customer from scattered signals and decide against a margin floor. It needs these
capabilities; what exists is marked. Order is by how much v3 depends on each.

1. **Capture from units (AMC-REQ-12).** Units from the ingestion tool, an extractor port the consumer supplies, grounding and authority checks, subject
   resolution and a coverage metric (a unit that resolves to subject S with no record for S). Exists in part: grounding (a10), dedupe (a11), subject (a13).
2. **Derived inference with lineage and cascade (AMC-REQ-8, trimmed, now justified).** The agent's "customer picture" is an inference derived from signals.
   When a signal is superseded (a competitor review withdrawn) the inference must be marked stale or re-derived. Needs: records derived from a stale or
   superseded record follow it to COLD (cascade), and revalidation may HOLD instead of retire. Exists: `derived_from`, `Lineage.derivatives`, premise
   invalidation of the record's own `depends_on` only.
3. **Corroboration.** The same cue from independent sources should raise confidence, not collapse into one record. Dedupe keys on source, so
   different sources are kept, but nothing counts them. Needs: a corroboration count over records with the same subject and normalised claim, readable at
   recall and usable by the admission trust score. Exists: trust threshold and an evidence ledger for outcomes, not for corroboration.
4. **Contradiction between signals.** "Threatens to leave" and "renewed" are a semantic conflict. The module's contradiction detection is lexical
   (`learning/contradiction.py`). Needs a consumer-supplied `ContradictionJudge` port (like `EvidenceJudge`) so supersession by recency, confidence or
   authority can act on it. Exists: recency, confidence and authority resolution once a conflict is found.
5. **Source reliability.** A press item, a CRM note and a customer email carry different weight. Needs the authority ranking to be keyed by source type
   as data, not only by label. Exists: `AuthorityPolicy` and ranking; revalidation now keeps the original authority (a12).
6. **Subject-scoped recall of the whole picture.** `list(subject=)` and `search(subject=)` exist (a13). v3 also needs "everything about subject S, newest
   first, with what superseded what" in one call. Exists in pieces (`list_retired`, lineage); no single read.
7. **Efficiency signals for the article.** Memory reuse (a recalled picture replaced a research call) belongs to the harness's telemetry, not the module.
   The module can expose recall hit counts per subject. Exists: recall log and SLI collector.
8. **Policy binding for the floor.** A decision recorded under margin floor 40% should go stale when the Council changes it. Exists: `valid_under` and
   `PolicyChangeInvalidator` (no change needed).

Not memory's: the margin formula, the research tool and its corpus, the oracle, choosing which unit to quote, the claim vocabulary and authority values.
