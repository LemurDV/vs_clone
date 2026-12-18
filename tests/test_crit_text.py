from entities.damage_text import DamageText
from settings import CRIT, RED


def test_critical_text_has_exclamation_and_bright_color():
    crit = DamageText(0, 0, damage=30, is_critical=True)

    assert crit.text == "30!"
    assert crit.base_color == CRIT


def test_normal_damage_text_unchanged():
    normal = DamageText(0, 0, damage=30, is_critical=False)

    assert normal.text == "30"
    assert normal.base_color == RED


def test_critical_text_is_larger_than_normal():
    crit = DamageText(0, 0, damage=30, is_critical=True)
    normal = DamageText(0, 0, damage=30, is_critical=False)

    assert crit.surface.get_height() > normal.surface.get_height()
