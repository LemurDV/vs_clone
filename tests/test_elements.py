from unittest.mock import patch

import pytest

from elements import BloodElement, ToxicElement, WaterElement, WindElement
from entities.enemies import BatEnemy
from game import Game
from settings import (
    BLOOD_MAX_LEVEL,
    TOXIC_MAX_LEVEL,
    WATER_CHANCE_STEP,
    WATER_MAX_LEVEL,
    WIND_MAX_LEVEL,
    blood_bleed_chance,
    blood_bleed_damage_ratio,
    blood_heal_ratio,
    toxic_poison_chance,
    toxic_poison_damage_ratio,
    water_splash_chance,
)
from systems.effect_manager import EffectType
from weapons import AxeWeapon, ScytheWeapon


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
        assert toxic_poison_damage_ratio(level) == level * 0.15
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
    assert effect.damage_per_tick == max(1, int(weapon_damage * 0.15))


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
        assert blood_bleed_damage_ratio(level) == level * 0.45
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
    assert effect.damage_per_tick == max(1, int(weapon_damage * 0.45))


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
    # кровотечение 100% от самого оружия
    scythe = ScytheWeapon(causes_bleeding_chance=1.0)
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
    # Свой стак элемента (int(урон * 2.25)) сюда не попал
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


# --- Вода ---


def test_water_splash_chance_is_scaled_by_level():
    for level in range(1, WATER_MAX_LEVEL + 1):
        assert water_splash_chance(level) == level * WATER_CHANCE_STEP
    assert water_splash_chance(5) == 0.5


def test_water_splash_damages_neighbors_but_not_far_enemies():
    game = make_game_with_element(WaterElement(level=5))
    enemy = make_living_enemy()
    neighbor = make_living_enemy()
    neighbor.move(50, 0)  # в радиусе всплеска (50px)
    far = make_living_enemy()
    far.move(300, 0)  # вне радиуса
    axe = AxeWeapon()
    game.player.add_weapon(axe)
    game.enemy_manager.enemies.extend([enemy, neighbor, far])
    game.enemy_manager.rebuild_grid()

    neighbor_health_before = neighbor.health
    far_health_before = far.health

    with patch("random.random", return_value=0.0):  # всплеск всегда
        hit_enemy(game, enemy, axe)

    splash_damage = max(1, int(axe.get_damage() * 0.5))
    assert neighbor.health == neighbor_health_before - splash_damage
    assert far.health == far_health_before


def test_water_splash_chance_misses():
    game = make_game_with_element(WaterElement(level=1))  # шанс 10%
    enemy = make_living_enemy()
    neighbor = make_living_enemy()
    neighbor.move(40, 0)
    axe = AxeWeapon()
    game.player.add_weapon(axe)
    game.enemy_manager.enemies.extend([enemy, neighbor])
    game.enemy_manager.rebuild_grid()

    neighbor_health_before = neighbor.health

    # Бросок 0.9 выше шанса 10% - всплеска нет
    with patch("random.random", return_value=0.9):
        hit_enemy(game, enemy, axe)

    assert neighbor.health == neighbor_health_before


# --- Ветер ---


def test_wind_gives_crit_stats_per_level():
    # +3% к шансу и урону крита за уровень, 5 уровень = 15%
    game = Game()
    base_chance = game.player.critical_chance
    base_damage = game.player.critical_damage

    game.player.add_element(WindElement(level=3))
    assert game.player.critical_chance == pytest.approx(base_chance + 0.09)
    assert game.player.critical_damage == pytest.approx(base_damage + 0.09)

    game = Game()
    base_chance = game.player.critical_chance
    base_damage = game.player.critical_damage
    game.player.add_element(WindElement(level=WIND_MAX_LEVEL))
    assert game.player.critical_chance == pytest.approx(base_chance + 0.15)
    assert game.player.critical_damage == pytest.approx(base_damage + 0.15)
