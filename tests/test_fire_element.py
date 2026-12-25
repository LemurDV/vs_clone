from unittest.mock import patch

from elements import FireElement
from entities.enemies import BatEnemy
from game import Game
from settings import (
    FIRE_MAX_LEVEL,
    fire_burn_chance,
    fire_burn_damage_ratio,
)
from systems.effect_manager import EffectType
from weapons import AxeWeapon, LightningBallWeapon


def make_game_with_fire(level: int = 1):
    game = Game()
    game.player.add_element(FireElement(level=level))
    return game


def make_living_enemy():
    enemy = BatEnemy(400, 300)
    enemy.health = 1_000_000
    enemy.max_health = 1_000_000
    return enemy


def hit_enemy(game, enemy, weapon):
    game.collision_system.deal_damage_to_enemies([enemy], weapon)


def test_fire_chance_and_ratio_are_scaled_by_level():
    for level in range(1, FIRE_MAX_LEVEL + 1):
        assert fire_burn_chance(level) == min(0.5, level * 0.1)
        assert fire_burn_damage_ratio(level) == level * 0.1
    assert fire_burn_chance(1) == 0.1
    assert fire_burn_chance(FIRE_MAX_LEVEL) == 0.5  # потолок 50%


def test_fire_ignites_enemy_on_hit():
    game = make_game_with_fire(level=1)
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):  # всегда срабатывает
        hit_enemy(game, enemy, axe)

    assert EffectType.BURN in enemy.active_effects


def test_fire_chance_grows_with_level():
    game = make_game_with_fire(level=1)
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    # 50% бросок выше шанса 1 уровня (10%) - не подожгли
    with patch("random.random", return_value=0.5):
        hit_enemy(game, enemy, axe)
    assert EffectType.BURN not in enemy.active_effects

    # 5 уровень (50%) - подожгли
    game = make_game_with_fire(level=5)
    enemy = make_living_enemy()
    game.player.add_weapon(axe)
    with patch("random.random", return_value=0.49):
        hit_enemy(game, enemy, axe)
    assert EffectType.BURN in enemy.active_effects


def test_fire_burn_damage_scales_with_weapon_damage():
    game = make_game_with_fire(level=1)
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)

    effect = enemy.active_effects[EffectType.BURN]
    weapon_damage = axe.get_damage()
    assert effect.damage_per_tick == max(1, int(weapon_damage * 0.1))


def test_fire_burn_damage_half_at_max_level():
    game = make_game_with_fire(level=5)
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)

    effect = enemy.active_effects[EffectType.BURN]
    assert effect.damage_per_tick == int(axe.get_damage() * 0.5)


def test_fire_does_not_restack_burning_enemy():
    game = make_game_with_fire(level=5)
    enemy = make_living_enemy()
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, axe)
    effect = enemy.active_effects[EffectType.BURN]
    stacks_before = effect.current_stack_count
    damage_before = effect.damage_per_tick

    # Повторные попадания по горящему не усиливают горение от элемента
    for _ in range(3):
        hit_enemy(game, enemy, axe)

    assert effect.current_stack_count == stacks_before
    assert effect.damage_per_tick == damage_before


def test_weapon_own_burn_chance_keeps_default_base_damage():
    game = Game()  # без элемента огня
    enemy = make_living_enemy()
    ball = LightningBallWeapon(causes_burn_chance=1.0)
    game.player.add_weapon(ball)

    with patch("random.random", return_value=0.0):
        hit_enemy(game, enemy, ball)

    effect = enemy.active_effects[EffectType.BURN]
    assert effect.damage_per_tick == 1  # прежнее поведение оружия
