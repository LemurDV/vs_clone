from types import SimpleNamespace

import pygame

from entities.enemies import BatEnemy
from game import Game
from systems.effect_manager import EffectManager, EffectType


def make_enemy(game, hp=9999):
    enemy = BatEnemy(x=500, y=500)
    enemy.health = hp
    enemy.max_health = hp
    game.enemy_manager.enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return enemy


def weapon_stub(bleed_damage=5, poison_damage=4):
    return SimpleNamespace(bleed_damage=bleed_damage, poison_damage=poison_damage)


def force_tick(enemy):
    """Отодвинуть метку последнего тика - следующий update_statuses тикает"""
    for effect in enemy.active_effects.values():
        effect.last_tick_time = pygame.time.get_ticks() - (
            effect.tick_interval + 1
        )


def test_double_tick_multiplies_poison_tick():
    game = Game()
    enemy = make_enemy(game)
    enemy.apply_effect(
        EffectManager.create_poison_effect(weapon_stub(poison_damage=4))
    )
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    assert before - enemy.health == 4


def test_double_tick_doubles_poison_tick():
    game = Game()
    game.player.legendary_powers = {"double_tick"}
    enemy = make_enemy(game)
    enemy.apply_effect(
        EffectManager.create_poison_effect(weapon_stub(poison_damage=4))
    )
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    assert before - enemy.health == 8


def test_double_tick_doubles_bleed_tick():
    game = Game()
    game.player.legendary_powers = {"double_tick"}
    enemy = make_enemy(game)
    enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()))
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    # База кровотечения: bleed_damage x2 = 10, тик удвоен
    assert before - enemy.health == 20


def test_double_tick_leaves_slow_untouched():
    game = Game()
    game.player.legendary_powers = {"double_tick"}
    enemy = make_enemy(game)
    enemy.apply_effect(EffectManager.create_slow_effect(0.6, 1000))
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    # Замедление урона не наносит - множитель тика ни при чём
    assert before - enemy.health == 0
    assert enemy.speed_factor() == 0.6


def test_stacks_grow_linearly_burn():
    enemy = BatEnemy(x=0, y=0)
    effect = EffectManager.create_burn_effect(None, base_damage=2)
    enemy.apply_effect(effect)
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 2
    enemy.apply_effect(EffectManager.create_burn_effect(None, base_damage=2))
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 4
    enemy.apply_effect(EffectManager.create_burn_effect(None, base_damage=2))
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 6
    enemy.apply_effect(EffectManager.create_burn_effect(None, base_damage=2))
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 8


def test_stacks_grow_linearly_poison_caps():
    enemy = BatEnemy(x=0, y=0)
    for _ in range(5):
        enemy.apply_effect(
            EffectManager.create_poison_effect(weapon_stub(poison_damage=5))
        )
    effect = enemy.active_effects[EffectType.POISON]
    assert effect.current_stack_count == 5
    # Линейно: 5 стаков x база 5 = 25 (кап совпадает)
    assert effect.damage_per_tick == 25


def test_bleed_behavior_unchanged_after_fix():
    enemy = BatEnemy(x=0, y=0)
    for _ in range(3):
        enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()))
    effect = enemy.active_effects[EffectType.BLEED]
    # База 10, кап 30, 3 стака - как и до фикса
    assert effect.damage_per_tick == 30
    # Четвёртая аппликация не растёт: лимит стаков достигнут
    enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()))
    assert effect.damage_per_tick == 30
    assert effect.current_stack_count == 3


def test_debug_spawn_adds_legendary_to_inventory(tmp_path):
    from meta.save import MetaSave

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    game = Game(meta_save=meta)
    game.spawn_debug_legendary()
    assert len(meta.inventory) == 1
    item = meta.inventory[0]
    assert item.rarity == "orange"
    assert item.legendary_power == "double_tick"
