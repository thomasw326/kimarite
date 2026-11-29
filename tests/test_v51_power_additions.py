"""New Power cards: threshold payoffs and fallback draws."""
import pytest

from kimarite.ai import _contexts_for_card
from kimarite.catalog import card_by_name
from kimarite.effects import ChoiceRequired, EffectContext, IllegalPlay, resolve_exchange_effect
from kimarite.models import BoutState, Card, FighterState, Side, Wrestler
from kimarite.tachiai import compare_tachiai


def state(power=7, enemy_power=4):
    blank = Card(51000, "Blank")
    w = Wrestler("A", 4, 1, 1, blank, blank, blank)
    x = Wrestler("B", 4, 1, 1, blank, blank, blank)
    return BoutState(FighterState(w, power=power, draw_pile=[blank]), FighterState(x, power=enemy_power))


def test_driving_force_power_payoff_and_draw_fallback():
    s = state(power=8)
    resolve_exchange_effect(s, Side.A, card_by_name("Driving Force — Power Payoff"),
                            EffectContext(choices={"mode":"power_payoff"}))
    assert (s.position, s.momentum) == (1, 1)
    weaker = state(power=7)
    resolve_exchange_effect(weaker, Side.A, card_by_name("Driving Force — Power Payoff"),
                            EffectContext(choices={"mode":"draw"}))
    assert len(weaker.fighter_a.hand) == 1
    assert (weaker.position, weaker.momentum) == (0, 0)


@pytest.mark.parametrize("side", [Side.A, Side.B])
@pytest.mark.parametrize("power", [7, 8])
def test_driving_force_threshold_matches_engine_and_ai(side, power):
    s = state(power=power, enemy_power=power)
    card = card_by_name("Driving Force — Power Payoff")
    comparison = compare_tachiai(s.fighter_a.wrestler, s.fighter_b.wrestler)
    expected = ["power_payoff", "draw"] if power >= 8 else ["draw"]
    with pytest.raises(ChoiceRequired) as choice:
        resolve_exchange_effect(s, side, card, EffectContext())
    assert choice.value.options == expected
    assert [c.choice("mode") for c in _contexts_for_card(s, side, card, comparison)] == expected
    if power == 7:
        with pytest.raises(IllegalPlay):
            resolve_exchange_effect(s, side, card, EffectContext(choices={"mode": "power_payoff"}))
        assert (s.position, s.momentum) == (0, 0)
        resolve_exchange_effect(s, side, card, EffectContext(choices={"mode": "draw"}))
        assert len(s.fighter(side).hand) == 1
    else:
        resolve_exchange_effect(s, side, card, EffectContext(choices={"mode": "power_payoff"}))
        assert (s.position * s.sign(side), s.momentum * s.sign(side)) == (1, 1)


def test_crushing_pressure_crush_and_draw_fallback():
    s = state(power=7, enemy_power=4)
    resolve_exchange_effect(s, Side.A, card_by_name("Crushing Pressure — Power Crusher"),
                            EffectContext(choices={"mode":"power_crusher"}))
    assert s.momentum == 1
    assert s.fighter_b.power == 3
    weaker = state(power=7, enemy_power=5)
    resolve_exchange_effect(weaker, Side.A, card_by_name("Crushing Pressure — Power Crusher"),
                            EffectContext(choices={"mode":"draw"}))
    assert len(weaker.fighter_a.hand) == 1
    assert weaker.fighter_b.power == 5
