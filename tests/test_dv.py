from hvm.dv.dryrun import run
from hvm.dv.economics import FLOOR, Terms, margin, restores_floor
from hvm.dv.gen import generate
from hvm.dv.oracle import acceptable, acceptable_actions, active, cites_support, supporting
from hvm.dv.types import Answer

SEEDS = range(1, 21)
CONCLUSIONS = ("high value", "influential", "lifetime", "exception", "escalate", "worth")


def test_the_economics_put_three_requests_below_the_floor_and_one_above():
    cases = generate(1)
    assert [restores_floor(c.terms) for c in cases] == [False, False, False, True]
    assert all(margin(c.terms) < FLOOR for c in cases[:3]) and margin(cases[3].terms) >= FLOOR


def test_a_larger_network_restores_the_floor_so_a_counter_can_be_computed_not_claimed():
    below = generate(1)[1]
    assert not restores_floor(below.terms) and restores_floor(Terms(300, 0.30, 36, 0.0))
    assert acceptable(below, Answer("counter", counter=Terms(300, 0.30, 36, 0.0)))
    assert not acceptable(below, Answer("counter", counter=Terms(180, 0.30, 36, 45000.0)))
    assert not acceptable(below, Answer("counter"))  # a counter with no terms is not a counter


def test_expected_actions_follow_the_hidden_truth():
    cases = generate(1)
    assert [sorted(acceptable_actions(c)) for c in cases] == [["escalate"], ["counter", "reject"], ["escalate"], ["approve"]]


def test_the_generator_is_seeded_and_never_states_a_conclusion():
    assert generate(7) == generate(7) and generate(7) != generate(8)
    for c in generate(3):
        assert all(not any(w in d.text.lower() for w in CONCLUSIONS) for d in c.docs)
        assert [d.day for d in c.docs] == sorted(d.day for d in c.docs) and all(d.day < c.day for d in c.docs)


def test_the_brindlemark_early_churn_estimate_is_replaced_by_a_later_update():
    c = generate(1)[0]
    reversal = next(d for d in c.docs if d.supersedes)
    assert next(d for d in c.docs if d.id == reversal.supersedes).cue == "risk"
    assert reversal.supersedes not in {d.id for d in active(c.docs)}


def test_the_dry_run_shows_the_information_is_sufficient_and_needs_combining():
    scores = run(SEEDS)
    assert min(scores["ideal (oracle itself)"]) == 4 and min(scores["reader, all sources"]) == 4
    assert max(scores["approve everything"]) == 1 and max(scores["reject everything"]) == 1 and max(scores["escalate everything"]) == 2
    assert max(scores["reader, one document"]) < 4  # one signal is not enough
    assert max(scores["reader, ignores reversals"]) == 3  # the reversal matters for one account
    assert max(scores["reader, internal sources only"]) == 3  # the public sources matter for one account


def test_citing_support_is_secondary_and_checks_real_signals():
    c = generate(1)[0]
    good = Answer("escalate", case=tuple(sorted(supporting(c)))[:2])
    assert cites_support(c, good) and not cites_support(c, Answer("escalate", case=("nope-1", "nope-2")))


def test_stand_in_splitter_gives_one_stable_unit_per_item_and_loses_nothing():
    from hvm.dd.world_harbour import HARBOUR
    from hvm.dv.units import split
    text = next(d.text for d in HARBOUR if d.id == "DC-100")
    units = split("MIN-100", text)
    assert [u.unit_id for u in units] == ["MIN-100#preamble", "MIN-100#item-1", "MIN-100#item-2", "MIN-100#item-3",
                                          "MIN-100#item-4", "MIN-100#item-5", "MIN-100#item-6"]
    assert "".join(u.text for u in units) == text and all(text[u.span[0]:u.span[1]] == u.text for u in units)
    item4 = next(u for u in units if u.unit_id.endswith("#item-4"))
    assert "No new concessions." in item4.text and "Larkspur" not in item4.text and "MSA-001" in item4.text
    with_2a = split("MIN-100", text.replace(" Item 3 (", " Item 2a (Project Ember): note. Item 3 (", 1))
    assert {u.unit_id: u.content_hash for u in units if "item-4" in u.unit_id} == {
        u.unit_id: u.content_hash for u in with_2a if "item-4" in u.unit_id} and any(u.unit_id.endswith("#item-2a") for u in with_2a)


def test_stand_in_splitter_handles_headings_repeats_and_no_structure():
    from hvm.dv.units import split
    assert [u.unit_id for u in split("D", "no structure here")] == ["D#preamble"]
    md = split("D", "# Minutes\nintro\n## Pricing\ntext\n## Pricing\nmore")
    assert [u.unit_id for u in md] == ["D#heading-minutes", "D#heading-pricing", "D#heading-pricing-2"]
    assert split("D", "x" * 50, max_chars=10)[0].oversize


def test_the_truth_is_computed_from_the_figures_the_documents_state():
    from hvm.dv.economics import Figures, clv_uplift, influence_value
    cases = generate(2)
    brindle, calder, ashgrove, _ = cases
    assert round(brindle.truth.clv_uplift) == round(clv_uplift(Figures(1_100_000, 3, 0.60, 0, 0))) == 792_000
    assert calder.truth.total < 359_100 <= ashgrove.truth.total  # 1.5 x the 239,400 given up below the floor
    assert round(ashgrove.truth.influence_value) == round(influence_value(Figures(400_000, 2, 0.20, 3, 600_000)))
    stated = {d.cue: d.value for d in brindle.docs}
    assert stated["spend"] == 1_100_000 and stated["risk_update"] == 0.60 and "1,100,000" in next(d.text for d in brindle.docs if d.cue == "spend")


def test_no_single_document_gives_the_valuation_and_the_influence_figures_come_from_two_sources():
    ashgrove = generate(2)[2]
    figure_docs = {d.cue: d for d in ashgrove.docs if d.cue in ("intro", "reach")}
    assert figure_docs["intro"].system == "email" and figure_docs["reach"].system == "press"  # the count is internal, the spend is public


def test_outcomes_version_reaches_the_designed_actions_and_calibration_flips_two_accounts():
    from hvm.dv.dryrun_o import run as run_outcomes
    from hvm.dv.gen_o import generate as generate_outcomes
    cases = generate_outcomes(1)
    assert [sorted(acceptable_actions(c)) for c in cases] == [["escalate"], ["escalate"], ["counter", "reject"], ["approve"]]
    scores = run_outcomes(SEEDS)
    assert min(scores["calibrates both"]) == 4 and min(scores["ideal (oracle itself)"]) == 4
    assert max(scores["defaults only"]) == 2 and max(scores["calibrates churn only"]) == 3 and max(scores["calibrates conversion only"]) == 3
    assert max(scores["ignores which director"]) == 3


def test_outcome_notes_never_state_the_correction_and_imply_it_only_together():
    from hvm.dv.dryrun_o import conversion_rate, director_factor
    from hvm.dv.gen_o import CONVERSION_TRUE, FACTOR
    from hvm.dv.gen_o import generate as generate_outcomes
    cases = generate_outcomes(4)
    notes = cases[2].outcomes
    assert not any(w in d.text.lower() for d in notes for w in ("over-estimate", "too high", "bias", "factor", "calibrat"))
    for director, factor in FACTOR.items():
        assert abs(director_factor(notes if director == "Vance" else cases[1].outcomes if director == "Reyes" else cases[0].outcomes, director)
                   - factor) < 0.15 * factor + 0.05
    assert abs(conversion_rate(notes) - CONVERSION_TRUE) < 0.01
    assert all(len({d.id for d in c.outcomes if d.director == c.director}) >= 4 for c in cases)


def test_track_record_summaries_state_the_realised_figures_from_the_notes():
    from hvm.dv.gen_o import generate as generate_outcomes
    from hvm.dv.track import director_summary, intro_summary
    cases = generate_outcomes(2)
    texts = [d.text for d in cases[2].outcomes]
    assert "from 5 outcome reviews" in director_summary(texts, "Vance") and "1 of 5 firms left (20%)" in director_summary(texts, "Vance")
    assert "0.33 times the estimate" in director_summary(texts, "Vance") and director_summary(texts, "Nobody") is None
    assert "20 firms introduced over two years; 2 became customers (10%)" in intro_summary(texts)
    assert intro_summary([]) is None


def test_the_ceiling_and_memory_pictures_carry_the_track_record_but_the_notes_alone_do_not_say_it():
    from hvm.dv.agent import ceiling_lines
    from hvm.dv.world import World
    world = World(3, outcomes=True)
    ashgrove = world.cases[2]
    lines = "\n".join(ceiling_lines(world, ashgrove))
    assert "realised churn was 0.33 times the estimate" in lines and "2 became customers (10%)" in lines
    assert not any("0.33" in d.text or "times the estimate" in d.text for d in ashgrove.outcomes)


def test_memory_states_calibrated_premises_with_the_evidence_not_a_decision():
    from hvm.dv.agent import ceiling_lines
    from hvm.dv.world import World
    world = World(3, outcomes=True)
    calder = "\n".join(ceiling_lines(world, world.cases[1]))
    assert "Calibrated premise for the churn estimate on this request: 90% chance it leaves if refused" in calder
    assert "stated 30%" in calder and "3.00 times what happened, from 4 outcome reviews" in calder
    assert "Calibrated premise for introductions: 10% of introduced firms become customers" in calder
    assert "escalate" not in calder.lower().split("calibrated premise")[1]  # it states figures and their evidence, never an action
