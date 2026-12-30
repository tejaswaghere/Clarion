from math import inf, log2, nan

import pytest
from hypothesis import given
from hypothesis import strategies as st

from clarion_engine.decision import (
    Hypothesis,
    aggregate,
    disagreement,
    entropy,
    evpi,
    expected_loss,
    information,
    minimum_risk,
    normalize,
    normalized_entropy,
    validate,
)

LOSS = ((0, 1), (1, 0))
PRIOR = (0.5, 0.5)


@pytest.mark.parametrize("p", [(), (0, 0), (-1, 2), (nan, 1), (inf, 0), (1.1,), (0.2, 0.4)])
def test_invalid(p):
    with pytest.raises(ValueError):
        validate(p)


@pytest.mark.parametrize("weights", [(), (0,), (-1, 2), (inf, 1), (nan,)])
def test_bad_weights(weights):
    with pytest.raises(ValueError):
        normalize(weights)


def test_scale_and_entropy():
    assert normalize((1e308, 1e308)) == PRIOR
    assert entropy((1, 0)) == normalized_entropy((1,)) == 0
    assert normalized_entropy((0.5, 0.5, 0, 0)) == 0.5
    assert entropy(normalize((1, 1, 1))) == pytest.approx(log2(3))
    assert disagreement((1.0, 1e-30)) == 2e-30


def test_merge_actions_but_reject_duplicate_ids():
    h = Hypothesis("views", "A", 0.5)
    assert aggregate((h, Hypothesis("shares", "A", 0.5))) == {"A": 1}
    assert disagreement(PRIOR) == 0.5
    with pytest.raises(ValueError):
        aggregate((h, h))
    with pytest.raises(ValueError):
        aggregate([])


def test_asymmetric_irreducible_loss():
    losses = ((1, 6), (3, 2))
    assert minimum_risk(PRIOR, losses) == (1, 2.5)
    assert evpi(PRIOR, losses) == 1
    assert expected_loss(PRIOR, losses[0]) == 3.5
    assert minimum_risk(PRIOR, LOSS) == (0, 0.5)


def test_noisy_channel():
    result = information(PRIOR, LOSS, ((0.75, 0.25), (0.25, 0.75)))
    assert result.evsi == 0.25
    assert result.gain_bits == pytest.approx(1 - entropy((0.75, 0.25)))
    assert result.net_value(0.3) == pytest.approx(-0.05)
    assert result.replies[1].posterior == (0.25, 0.75)
    assert result.replies[1].action == 1
    with pytest.raises(ValueError):
        result.net_value(-1)


def test_impossible_and_uninformative():
    result = information((1, 0), LOSS, ((1, 0), (0, 1)))
    assert result.replies[1] is None
    assert result.evsi == result.gain_bits == 0
    assert information(PRIOR, LOSS, (PRIOR, PRIOR)).evsi == 0


@pytest.mark.parametrize(
    "losses,channel",
    [
        ((), LOSS),
        (((0,),), LOSS),
        (((-1, 0),), LOSS),
        (((nan, 0),), LOSS),
        (LOSS, ((1,),)),
        (LOSS, ((1,), PRIOR)),
        (LOSS, ((0.3, 0.3), PRIOR)),
    ],
)
def test_invalid_matrices(losses, channel):
    with pytest.raises(ValueError):
        information(PRIOR, losses, channel)


@given(st.floats(0, 1), st.floats(0, 1), st.floats(0, 1))
def test_information_bounds(x, y, z):
    p = (x, 1 - x)
    info = information(p, LOSS, ((y, 1 - y), (z, 1 - z)))
    assert 0 <= info.evsi <= evpi(p, LOSS) + 1e-12
    assert 0 <= info.gain_bits <= entropy(p) + 1e-12
    assert information(p, LOSS, LOSS).evsi == pytest.approx(min(p))
    assert disagreement(p) == pytest.approx(1 - sum(v * v for v in p))
