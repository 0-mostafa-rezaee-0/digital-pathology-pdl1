import numpy as np
import pytest

from pdl1score import Counts, cps_interval, tps_interval, wilson
from pdl1score.intervals import cells_needed, side_of_cutoff


def test_wilson_known_value():
    lo, hi = wilson(15, 148)                      # Newcombe 1998: 81/263 and 15/148 are textbook cases
    assert (round(lo, 4), round(hi, 4)) == (0.0624, 0.1605)


def test_wilson_edges():
    assert wilson(0, 0) == (0.0, 1.0)
    assert wilson(0, 50)[0] == 0 and wilson(50, 50)[1] == 1
    with pytest.raises(ValueError):
        wilson(6, 5)


def test_zero_stained_in_100_does_not_exclude_one_percent():
    assert side_of_cutoff(tps_interval(Counts(0, 100, 0)), 1) == "undecided"
    assert side_of_cutoff(tps_interval(Counts(0, 381, 0)), 1) == "below"


@pytest.mark.parametrize("p,rate,n", [(0.02, 0.05, 200), (0.3, 0.1, 100), (0.0, 0.02, 400), (0.1, 0.4, 150)])
def test_intervals_hold_the_truth_about_95_percent_of_the_time(p, rate, n):
    """Independent cells: n tumour cells, and stained immune cells met along the way (a Poisson
    number given each gap between tumour cells, hence negative binomial in total)."""
    rng = np.random.default_rng(1)
    a = rng.binomial(n, p, 6000)
    b = rng.negative_binomial(n, 1 / (1 + rate), 6000)
    truth = 100 * (p + rate)
    hit = [lo <= truth <= hi for lo, hi in (cps_interval(Counts(int(x), int(n - x), int(y)), capped=False) for x, y in zip(a, b))]
    assert 0.93 <= np.mean(hit) <= 0.985


def test_cps_interval_reduces_to_wilson_without_immune_cells_up_to_the_immune_part():
    c = Counts(30, 70, 0)
    t, q = tps_interval(c), cps_interval(c)
    assert q[0] == pytest.approx(t[0]) and q[1] >= t[1]      # zero seen still leaves room for some


def test_design_effect_widens():
    c = Counts(20, 180, 15)
    for f in (tps_interval, cps_interval):
        a, b = f(c), f(c, deff=8)
        assert b[0] < a[0] and b[1] > a[1]
        with pytest.raises(ValueError):
            f(c, deff=0.5)
    assert tps_interval(Counts(0, 0, 3)) is None and cps_interval(Counts(0, 0, 3)) is None


def test_cells_needed_delivers_its_promise():
    n = cells_needed(3, 1)
    rng = np.random.default_rng(2)
    clear = np.mean([wilson(k, n)[0] >= 0.01 for k in rng.binomial(n, 0.03, 20000)])
    assert 0.89 <= clear <= 0.94
    assert cells_needed(50, 50) is None
    assert cells_needed(3, 1, deff=4) == 4 * n
    assert cells_needed(2, 1) > cells_needed(5, 1)
