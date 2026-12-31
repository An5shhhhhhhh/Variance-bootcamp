import numpy as np
import pytest

from simulator import (
    BREACH,
    PASS,
    UNRESOLVED,
    IndependentModel,
    MarkovModel,
    Rules,
    sample_curves,
    simulate,
)
from stats import longest_losing_streaks


@pytest.mark.parametrize("win_prob, outcome, trades", [(1.0, PASS, 15),
                                                       (0.0, BREACH, 10)])
def test_touching_a_line_stops_the_path(win_prob, outcome, trades):
    result = simulate(IndependentModel(win_prob), Rules(), n_paths=10)
    assert (result.outcomes == outcome).all()
    assert (result.trades == trades).all()


def test_fractional_sizes_still_touch_the_line():
    rules = Rules(risk=0.1, target=1.0, drawdown=0.3)
    result = simulate(IndependentModel(0.0), rules, n_paths=1)
    assert result.trades[0] == 3


def test_trade_cap_leaves_paths_unresolved():
    result = simulate(IndependentModel(0.5), Rules(max_trades=9), n_paths=1000)
    assert (result.outcomes == UNRESOLVED).all()
    assert (result.trades == 9).all()


def test_same_seed_same_result():
    a = simulate(MarkovModel(), Rules(), n_paths=1000, seed=7)
    b = simulate(MarkovModel(), Rules(), n_paths=1000, seed=7)
    assert np.array_equal(a.outcomes, b.outcomes)


@pytest.mark.parametrize("model", [IndependentModel(0.5), MarkovModel()])
@pytest.mark.parametrize("cap", [None, 100])
def test_sample_curves_end_where_their_outcome_says(model, cap):
    rules = Rules(max_trades=cap)
    curves, outcomes = sample_curves(model, rules, n_paths=200)
    for curve, outcome in zip(curves, outcomes):
        inside = curve[:-1]
        assert ((inside < 3000) & (inside > -2000)).all()
        if outcome == PASS:
            assert curve[-1] >= 3000
        elif outcome == BREACH:
            assert curve[-1] <= -2000
        else:
            assert len(curve) == cap + 1


def test_longest_losing_streak():
    wins = np.array([[1, 0, 0, 1, 0], [0, 0, 0, 0, 0], [1, 1, 1, 1, 1]], dtype=bool)
    assert longest_losing_streaks(wins).tolist() == [2, 5, 0]


@pytest.mark.parametrize("bad", [{"risk": 0}, {"avg_loss": -1}, {"max_trades": 0}])
def test_bad_rules_are_rejected(bad):
    with pytest.raises(ValueError):
        Rules(**bad)
