import json
from pathlib import Path

import pytest

from pdl1score import CUTOFFS, Counts, count_cells, cps, evaluate_cutoffs, ic_area, score_counts, tps
from pdl1score.cells import IMMUNE, OTHER, TUMOUR
from pdl1score.cutoffs import is_positive

BY_KEY = {c.key: c for c in CUTOFFS}


def test_worked_example_from_the_lesson():
    c = Counts(tumour_pos=3, tumour_neg=197, immune_pos=17, immune_neg=80, other=60)
    assert tps(c) == pytest.approx(1.5)
    assert cps(c) == pytest.approx(10.0)


def test_unstained_immune_and_other_cells_change_nothing():
    a, b = Counts(5, 95, 10), Counts(5, 95, 10, immune_neg=5000, other=900)
    assert (tps(a), cps(a)) == (tps(b), cps(b))


def test_cps_is_capped_but_the_raw_value_is_kept():
    s = score_counts(Counts(40, 60, 90))
    assert s.cps == 100 and s.cps_uncapped == pytest.approx(130)


def test_no_tumour_cells_gives_no_score():
    s = score_counts(Counts(0, 0, 12), 5, 10)
    assert s.tps is None and s.cps is None and s.ic == 50 and not s.adequate


def test_adequacy_needs_100_tumour_cells():
    assert not score_counts(Counts(0, 99, 0)).adequate
    assert score_counts(Counts(0, 100, 0)).adequate


def test_count_cells_sorts_types_and_rejects_unknown_ones():
    c = count_cells([TUMOUR, TUMOUR, IMMUNE, IMMUNE, OTHER], [1, 0, 1, 0, 1])
    assert c == Counts(1, 1, 1, 1, 1)
    with pytest.raises(ValueError):
        count_cells([7], [1])
    with pytest.raises(ValueError):
        count_cells([TUMOUR], [1, 0])


def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        Counts(-1, 0, 0)
    with pytest.raises(ValueError):
        Counts(1.5, 0, 0)
    with pytest.raises(ValueError):
        ic_area(11, 10)


def test_cutoff_value_itself_is_positive():
    assert is_positive(BY_KEY["nsclc_tps1"], score_counts(Counts(1, 99, 0))) is True
    assert is_positive(BY_KEY["nsclc_tps50"], score_counts(Counts(50, 50, 0))) is True
    assert is_positive(BY_KEY["nsclc_tps50"], score_counts(Counts(499, 501, 0))) is False


def test_one_case_positive_by_cps_and_negative_by_tps():
    v = evaluate_cutoffs(score_counts(Counts(45, 5527, 332)))    # the bowel field A of the app
    assert v["nsclc_tps1"] is False and v["hnscc_cps1"] is True and v["tnbc_cps10"] is False


def test_sp142_is_positive_by_either_arm_and_unknown_without_areas():
    sp142 = BY_KEY["nsclc_sp142"]
    assert is_positive(sp142, score_counts(Counts(0, 100, 9), 12, 100)) is True
    assert is_positive(sp142, score_counts(Counts(60, 40, 0))) is True
    assert is_positive(sp142, score_counts(Counts(0, 100, 9))) is None
    assert is_positive(sp142, score_counts(Counts(0, 100, 9), 1, 100)) is False


def test_every_cutoff_has_a_source_listed_in_the_docs():
    text = (Path(__file__).parents[1] / "docs" / "sources.md").read_text(encoding="utf-8")
    assert all(f"`{c.source}`" in text for c in CUTOFFS)


def test_golden_file_still_matches_python():
    """The JavaScript tests read the same file, so this pins both languages to one answer."""
    g = json.loads((Path(__file__).parent / "golden.json").read_text())
    for row in g["cases"]:
        s = score_counts(Counts(*row["counts"]), *row["ic_areas"])
        assert s.__dict__ == pytest.approx(row["scores"])
        assert evaluate_cutoffs(s) == row["verdicts"]
