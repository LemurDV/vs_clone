from unittest.mock import patch

import pygame

from entities.enemies import BatEnemy, TreasureGoblin
from entities.loot.coin import Coin
from entities.loot.equipment_drop import EquipmentDrop
from entities.loot.health_potion import HealthPotion
from entities.loot.material_drop import MaterialDrop
from game import Game
from settings import (
    GOBLIN_COINS_MIN,
    GOBLIN_LIFETIME_MS,
    RING_COUNT,
    SPAWN_PACK_CHANCE_MAX,
    SPAWN_PACK_CHANCE_PER_MINUTE,
    SPAWN_PACK_MIN_MINUTE,
    SPAWN_RATE_MIN_MS,
    SWARM_COUNT_MIN,
    WAVE_BASE_COUNT,
    WAVE_WARNING_MS,
)
from systems.enemy_manager import ENEMY_POOL
from systems.run_events import RunEventManager


def kill(game, enemy):
    enemy.take_damage(10_000, game)


def test_effective_spawn_rate_accelerates_with_minutes():
    manager = Game().enemy_manager
    base_rate = manager.tier_data.spawn_rate_ms

    manager.elapsed_minutes = 0
    assert manager.effective_spawn_rate_ms() == base_rate

    manager.elapsed_minutes = 1
    faster = manager.effective_spawn_rate_ms()
    assert base_rate * 0.9 < faster < base_rate

    # Кламп снизу: даже на 20-й минуте спавн не непрерывный
    manager.elapsed_minutes = 20
    assert manager.effective_spawn_rate_ms() == SPAWN_RATE_MIN_MS


def test_spawn_pack_chance_grows_and_clamps():
    manager = Game().enemy_manager

    manager.elapsed_minutes = SPAWN_PACK_MIN_MINUTE - 1
    assert manager.spawn_pack_chance() == 0.0

    manager.elapsed_minutes = SPAWN_PACK_MIN_MINUTE + 5
    expected = 5 * SPAWN_PACK_CHANCE_PER_MINUTE
    assert manager.spawn_pack_chance() == expected

    manager.elapsed_minutes = SPAWN_PACK_MIN_MINUTE + 100
    assert manager.spawn_pack_chance() == SPAWN_PACK_CHANCE_MAX


def test_wave_spawns_enemies_in_arc():
    game = Game()
    manager = RunEventManager()
    before = len(game.enemy_manager.enemies)

    manager.trigger_wave(game, pygame.time.get_ticks())

    spawned = len(game.enemy_manager.enemies) - before
    assert spawned == WAVE_BASE_COUNT


def test_wave_warning_appears_before_wave():
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()
    manager.next_wave_time = now + WAVE_WARNING_MS - 100

    manager.update(game, now)

    assert manager.active_warning(now) == "ВОЛНА!"


def test_wave_fires_on_schedule_and_reschedules():
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()
    manager.next_wave_time = now

    manager.update(game, now)

    assert manager.next_wave_time > now


def test_swarm_event_spawns_weak_bats():
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()
    before = len(game.enemy_manager.enemies)

    with patch("random.choice", return_value="swarm"):
        manager.trigger_event(game, now)

    spawned = [
        enemy for enemy in game.enemy_manager.enemies[before:]
        if isinstance(enemy, BatEnemy)
    ]
    assert len(spawned) >= SWARM_COUNT_MIN
    # Рой ослаблен: вдвое меньше здоровья после множителей сложности
    assert spawned[0].health < BatEnemy(0, 0).health


def test_ring_event_spawns_full_circle():
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()
    before = len(game.enemy_manager.enemies)

    with patch("random.choice", return_value="ring"):
        manager.trigger_event(game, now)

    assert len(game.enemy_manager.enemies) - before == RING_COUNT


def test_goblin_event_spawns_single_goblin_with_banner():
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()

    with patch("random.choice", return_value="goblin"):
        manager.trigger_event(game, now)

    goblins = [
        enemy
        for enemy in game.enemy_manager.enemies
        if enemy.type_key == "treasure_goblin"
    ]
    assert len(goblins) == 1
    assert manager.active_warning(now) == "ЖАДИНА!"


def test_event_reschedules_after_trigger():
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()
    manager.next_event_time = now

    manager.trigger_event(game, now)

    assert manager.next_event_time > now


def test_goblin_not_in_regular_pool():
    assert TreasureGoblin not in ENEMY_POOL


def test_goblin_flees_when_player_is_close():
    game = Game()
    goblin = TreasureGoblin(
        game.player.rect.centerx + 100, game.player.rect.centery
    )
    distance_before = goblin.distance_to(game.player)

    goblin.update(game)

    assert goblin.distance_to(game.player) > distance_before


def test_goblin_despawns_after_lifetime_without_loot():
    game = Game()
    goblin = TreasureGoblin(400, 300)
    goblin.born_time = pygame.time.get_ticks() - GOBLIN_LIFETIME_MS - 1
    loot_before = len(game.loot_items)

    goblin.update(game)

    assert not goblin.active
    assert len(game.loot_items) == loot_before


def test_goblin_death_drops_fat_loot():
    game = Game()
    goblin = TreasureGoblin(400, 300)

    kill(game, goblin)

    coins = [item for item in game.loot_items if isinstance(item, Coin)]
    items = [
        item for item in game.loot_items if isinstance(item, EquipmentDrop)
    ]
    scraps = [
        item for item in game.loot_items if isinstance(item, MaterialDrop)
    ]
    potions = [
        item for item in game.loot_items if isinstance(item, HealthPotion)
    ]

    assert len(coins) >= GOBLIN_COINS_MIN
    assert len(items) == 1
    assert scraps
    assert len(potions) == 1


def test_master_switch_disables_dynamics(monkeypatch):
    import systems.run_events as module

    monkeypatch.setattr(module, "RUN_DYNAMICS_ENABLED", False)
    game = Game()
    manager = RunEventManager()
    now = pygame.time.get_ticks()
    manager.next_wave_time = now
    manager.next_event_time = now
    before = len(game.enemy_manager.enemies)

    manager.update(game, now)

    assert len(game.enemy_manager.enemies) == before
    assert manager.active_warning(now) is None
