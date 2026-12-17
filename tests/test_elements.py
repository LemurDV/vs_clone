from unittest.mock import patch

from elements import BloodElement, ToxicElement
from entities.enemies import BatEnemy
from game import Game
from settings import (
    BLOOD_MAX_LEVEL,
    TOXIC_MAX_LEVEL,
    blood_bleed_chance,
    blood_bleed_damage_ratio,
    blood_heal_ratio,
    toxic_poison_chance,
    toxic_poison_damage_ratio,
)
from systems.effect_manager import EffectType
from weapons import AxeWeapon, DemonicScytheWeapon


def make_game_with_element(element):
    game = Game()
    game.player.add_element(element)
    return game


def make_living_enemy():
    enemy = BatEnemy(400, 300)
    enemy.health = 1_000_000
    enemy.max_health = 1_000_000
    return enemy


def hit_enemy(game, enemy, weapon):
    game.collision_system.deal_damage_to_enemies([enemy], weapon)


# --- Токсик ---


def test_toxic_chance_and_ratio_are_scaled_by_level():
    for level in range(1, TOXIC_MAX_LEVEL + 1):
        assert toxic_poison_chance(level) == level * 0.15
        assert toxic_poison_damage_ratio(level) == level * 0.2
    assert toxic_poison_chance(1) == 0.15


def test_toxic_poisons_enemy_on_hit():
    game = make_game_with_element(ToxicElement(level=1))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):  # всегда срабатывает
        hit_enemy(game, enemy, axe)

    assert EffectType.POISON in enemy.active_effects


def test_toxic_chance_grows_with_level():
    game = make_game_with_element(ToxicElement(level=1))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    # Бросок 0.5 выше шанса 1 уровня (15%) - не отравили
    with patch("random.random", return_value=0.5):
        hit_enemy(game, enemy, axe)
    assert EffectType.POISON not in enemy.active_effects

    # 5 уровень (75%) - отравили
    game = make_game_with_element(ToxicElement(level=5))
    enemy = make_living_enemy()
    game.player.add_weapon(axe)
    with patch("random.random", return_value=0.5):
        hit_enemy(game, enemy, axe)
    assert EffectType.POISON in enemy.active_effects


def test_toxic_poison_damage_scales_with_weapon_damage():
    game = make_game_with_element(ToxicElement(level=1))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)

    effect = enemy.active_effects[EffectType.POISON]
    weapon_damage = axe.get_damage()
    assert effect.damage_per_tick == max(1, int(weapon_damage * 0.2))


def test_toxic_does_not_restack_poisoned_enemy():
    game = make_game_with_element(ToxicElement(level=5))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)
    effect = enemy.active_effects[EffectType.POISON]
    stacks_before = effect.current_stack_count

    # Повторные попадания по отравленному не усиливают яд от элемента
    for _ in range(3):
        hit_enemy(game, enemy, axe)

    assert effect.current_stack_count == stacks_before


# --- Кровь ---


def test_blood_ratios_are_scaled_by_level():
    for level in range(1, BLOOD_MAX_LEVEL + 1):
        assert blood_bleed_chance(level) == level * 0.15
        assert blood_bleed_damage_ratio(level) == level * 0.25
        assert blood_heal_ratio(level) == level * 0.05
    assert blood_bleed_chance(1) == 0.15


def test_blood_causes_bleeding_on_hit():
    game = make_game_with_element(BloodElement(level=1))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)

    assert EffectType.BLEED in enemy.active_effects


def test_blood_bleed_damage_scales_with_weapon_damage():
    game = make_game_with_element(BloodElement(level=1))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)

    effect = enemy.active_effects[EffectType.BLEED]
    weapon_damage = axe.get_damage()
    assert effect.damage_per_tick == max(1, int(weapon_damage * 0.25))


def test_blood_does_not_restack_bleeding_enemy():
    game = make_game_with_element(BloodElement(level=5))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)
    effect = enemy.active_effects[EffectType.BLEED]
    stacks_before = effect.current_stack_count

    for _ in range(3):
        hit_enemy(game, enemy, axe)

    assert effect.current_stack_count == stacks_before


def test_blood_does_not_restack_weapon_bleed():
    game = make_game_with_element(BloodElement(level=5))
    enemy = make_living_enemy()
    scythe = DemonicScytheWeapon()  # кровотечение 100% от самого оружия
    game.player.add_weapon(scythe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, scythe)

    # Кровотечение остаётся оружейным: тик bleed_damage * 2 = 2,
    # элемент его не перебивает
    effect = enemy.active_effects[EffectType.BLEED]
    assert effect.damage_per_tick == 2

    for _ in range(3):
        hit_enemy(game, enemy, scythe)

    # Повторные удары стекают только оружие: 3 стака по 2 = тик 6.
    # Свой стак элемента (int(урон * 1.25)) сюда не попал
    assert effect.current_stack_count == 3
    assert effect.damage_per_tick == 2 * 3


def test_blood_heals_share_of_damage_per_hit():
    game = make_game_with_element(BloodElement(level=1))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)
    game.player.take_damage(10)
    health_before = game.player.health

    with patch("random.random", return_value=0.9):  # кровотечения нет
        hit_enemy(game, enemy, axe)

    expected_heal = max(1, int(axe.get_damage() * 0.05))
    assert game.player.health == health_before + expected_heal


def test_blood_heal_scales_with_level():
    game = make_game_with_element(BloodElement(level=5))
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)
    game.player.take_damage(50)
    health_before = game.player.health

    hit_enemy(game, enemy, axe)

    expected_heal = max(1, int(axe.get_damage() * 0.25))
    assert game.player.health == health_before + expected_heal
