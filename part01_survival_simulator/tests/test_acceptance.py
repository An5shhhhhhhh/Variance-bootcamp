"""Acceptance values from the build spec. Do not edit them to make tests pass."""

import numpy as np
import pytest

from simulator import (
    IndependentModel,
    MarkovModel,
    Rules,
    generate_trades,
    simulate,
)
from stats import (
    expectancy,
    markov_long_run_win_rate,
    markov_win_rate_after_loss,
    session_positive_probability,
    streak_distribution,
    streak_probability,
)


@pytest.mark.parametrize("model, risk, breach", [
    (IndependentModel(0.45), 200, 0.957),
    (IndependentModel(0.45), 400, 0.863),
    (IndependentModel(0.50), 200, 0.600),
    (IndependentModel(0.50), 400, 0.615),
    (IndependentModel(0.55), 200, 0.129),
    (IndependentModel(0.55), 400, 0.316),
    (MarkovModel(), 200, 0.188),
    (MarkovModel(), 400, 0.359),
], ids=["ind45-200", "ind45-400", "ind50-200", "ind50-400",
        "ind55-200", "ind55-400", "markov-200", "markov-400"])
def test_breach_rate(model, risk, breach):
    result = simulate(model, Rules(risk=risk))
    assert result.breach_rate == pytest.approx(breach, abs=0.005)
    assert result.unresolved_rate == 0


def test_expectancy():
    assert expectancy(0.40, 2.0, 1.0) == pytest.approx(0.20)
    assert expectancy(0.40, 2.0, 1.5) == pytest.approx(-0.10)


@pytest.mark.parametrize("length, chance", [(5, 0.976), (8, 0.490)])
def test_losing_streaks(length, chance):
    assert streak_probability(0.40, 100, length) == pytest.approx(chance, abs=0.0005)
    simulated = streak_distribution(IndependentModel(0.40), 100)[length:].sum()
    assert simulated == pytest.approx(chance, abs=0.005)


def test_session_odds():
    assert session_positive_probability(0.40, 2, 1, 5) == pytest.approx(
        0.663, abs=0.0005)
    assert session_positive_probability(0.40, 2, 1, 5, 2) == pytest.approx(
        0.352, abs=0.0005)


def test_markov_formulas():
    assert markov_long_run_win_rate() == pytest.approx(0.55)
    assert markov_win_rate_after_loss() == pytest.approx(0.532, abs=0.0005)


def test_markov_generator_matches_formulas():
    wins = generate_trades(MarkovModel(), 20_000, 200, np.random.default_rng(1))
    assert wins.mean() == pytest.approx(0.55, abs=0.003)
    after_loss = wins[:, 1:][~wins[:, :-1]]
    assert after_loss.mean() == pytest.approx(0.532, abs=0.003)
