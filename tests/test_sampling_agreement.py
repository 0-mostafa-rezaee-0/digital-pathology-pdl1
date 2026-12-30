import numpy as np
import pytest

from pdl1score.agreement import cohen_kappa, detection_counts, f1, match_points, tps_category
from pdl1score.sampling import design_effect, patch_counts, random_counts


def grid(n=60):
    xy = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2).astype(float)
    return xy, xy[:, 0] < n / 2


def test_patch_on_a_split_field_is_far_worse_than_random():
    xy, pos = grid()
    rng = np.random.default_rng(0)
    d_patch = design_effect(patch_counts(xy, pos, 100, 2000, rng), 100, 0.5)
    d_five = design_effect(patch_counts(xy, pos, 100, 2000, rng, patches=5), 100, 0.5)
    d_random = design_effect(random_counts(pos, 100, 2000, rng), 100, 0.5)
    assert d_patch > 40 and 5 < d_five < d_patch / 2
    assert d_random == pytest.approx(1, abs=0.15)


def test_patch_on_a_shuffled_field_is_as_good_as_random():
    xy, pos = grid()
    rng = np.random.default_rng(0)
    d = design_effect(patch_counts(xy, rng.permutation(pos), 100, 3000, rng), 100, 0.5)
    assert 0.8 < d < 1.25


def test_patch_counts_refuses_impossible_plans():
    xy, pos = grid(5)
    with pytest.raises(ValueError):
        patch_counts(xy, pos, 26, 10, np.random.default_rng(0))
    with pytest.raises(ValueError):
        patch_counts(xy, pos, 11, 10, np.random.default_rng(0), patches=5)


def test_categories_and_kappa():
    assert [tps_category(v) for v in (0, 0.99, 1, 49.9, 50, 100)] == [0, 0, 1, 1, 2, 2]
    assert cohen_kappa([0, 0, 1, 1], [0, 0, 1, 1]) == 1
    assert cohen_kappa([0, 0, 1, 1], [0, 1, 0, 1]) == 0
    assert np.isnan(cohen_kappa([1, 1], [1, 1]))


def test_matching_is_one_to_one_and_closest_first():
    ref, pred = [[0, 0], [3, 0]], [[1, 0], [2.9, 0], [50, 50]]
    assert sorted(match_points(ref, pred, 5)) == [(0, 0), (1, 1)]
    assert match_points([], pred, 5) == []


def test_detection_counts_need_the_right_class():
    n = detection_counts([[0, 0], [10, 0]], [0, 1], [[0, 1], [10, 1], [30, 0]], [0, 0, 1], 3, 2)
    assert n.tolist() == [[1, 1, 0], [0, 1, 1]]
    assert f1(*n[0]) == pytest.approx(2 / 3) and np.isnan(f1(0, 0, 0))
