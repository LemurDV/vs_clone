from unittest.mock import patch

import pygame

from entities.enemies import BatEnemy
from game import Game
from settings import FROST_SLOW_FACTOR
from systems.effect_manager import EffectType
from weapons.frost_aura_weapon import FrostAuraWeapon, FrostZone
from weapons.railgun_weapon import RailgunWeapon
from weapons.spike_ring_weapon import SpikeRingWeapon


def add_enemy(game, x, y):
    enemy = BatEnemy(x=x, y=y)
    enemy.health = 9999
    enemy.max_health = 9999
    game.enemy_manager.enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return enemy


# ── Шипастое кольцо ─────────────────────────────────────────────────────────

def make_spike_arena(game):
    spikes = SpikeRingWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(spikes)
    return spikes


def test_spike_hits_enemy_in_contact():
    game = Game()
    spikes = make_spike_arena(game)
    player = game.player

    x, y = spikes.spike_positions(player)[0]
    enemy = add_enemy(game, int(x), int(y))

    spikes.update(game)
    assert enemy in spikes.hit_enemies


def test_spike_gate_blocks_repeated_hit():
    game = Game()
    spikes = make_spike_arena(game)
    player = game.player

    x, y = spikes.spike_positions(player)[0]
    enemy = add_enemy(game, int(x), int(y))

    spikes.update(game)
    spikes.reset_hit_enemies()
    spikes.update(game)
    # Ворота: повторный удар раньше hit_interval не проходит
    assert enemy not in spikes.hit_enemies


def test_projectile_bonus_adds_spikes():
    game = Game()
    spikes = make_spike_arena(game)
    game.player.bonus_projectiles = 2

    assert len(spikes.spike_positions(game.player)) == 4


def test_spike_level_up_adds_spike_and_radius():
    game = Game()
    spikes = make_spike_arena(game)
    spikes.orbit_radius = 60
    spikes.level_up()

    assert spikes.spike_count == 3
    assert spikes.damage == 6
    assert spikes.orbit_radius == 65  # уровень 2 - чётный, орбита +5


# ── Морозная позёмка ────────────────────────────────────────────────────────

def make_frost_arena(game):
    frost = FrostAuraWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(frost)
    return frost


def test_frost_slows_enemies_in_field():
    game = Game()
    frost = make_frost_arena(game)
    player = game.player

    enemy = add_enemy(game, player.rect.centerx + 50, player.rect.centery)
    frost.update(game)

    effect = enemy.active_effects[EffectType.SLOW]
    assert effect.speed_factor == FROST_SLOW_FACTOR
    assert enemy.speed_factor() == FROST_SLOW_FACTOR


def test_slow_expires_after_leaving_field():
    game = Game()
    frost = make_frost_arena(game)
    player = game.player

    enemy = add_enemy(game, player.rect.centerx + 50, player.rect.centery)
    frost.update(game)
    frost.slow_radius = 1  # враг теперь далеко за полем
    frost.update(game)

    # Статус жив, пока не истечёт длительность
    effect = enemy.active_effects[EffectType.SLOW]
    effect.start_time = pygame.time.get_ticks() - effect.duration - 1
    enemy.update_statuses(game)

    assert EffectType.SLOW not in enemy.active_effects
    assert enemy.speed_factor() == 1.0


def test_frost_zone_first_tick_immediate():
    now = pygame.time.get_ticks()
    zone = FrostZone(x=0, y=0, now=now)
    assert zone.can_damage(now)


def test_frost_zone_spawns_on_enemy_and_ticks_same_frame():
    game = Game()
    frost = make_frost_arena(game)
    player = game.player
    enemy = add_enemy(game, player.rect.centerx + 50, player.rect.centery)
    frost.last_spawn_time = -10_000

    with patch("weapons.frost_aura_weapon.random") as mock_random:
        mock_random.random.return_value = 0.0  # шанс таргетинга выпал
        mock_random.choice.return_value = enemy
        frost.update(game)

    assert frost.zones, "зона не заспавнилась"
    zone = frost.zones[0]
    assert (zone.x, zone.y) == (enemy.rect.centerx, enemy.rect.centery)
    # Зона бьёт в том же кадре, где заспавнилась
    assert enemy in frost.hit_enemies


def test_frost_zones_cap_and_level_growth():
    game = Game()
    frost = make_frost_arena(game)

    assert frost.max_zone_count() == 2
    frost.level = 2
    assert frost.max_zone_count() == 3


# ── Рельсотрон ──────────────────────────────────────────────────────────────

def make_railgun_arena(game):
    railgun = RailgunWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(railgun)
    return railgun


def test_railgun_hits_all_enemies_on_line():
    game = Game()
    railgun = make_railgun_arena(game)
    player = game.player

    first = add_enemy(game, player.rect.centerx + 100, player.rect.centery)
    second = add_enemy(game, player.rect.centerx + 250, player.rect.centery)
    railgun.last_attack_time = -10_000

    railgun.update(game)
    assert first in railgun.hit_enemies
    assert second in railgun.hit_enemies


def test_railgun_ignores_off_line_and_behind():
    game = Game()
    railgun = make_railgun_arena(game)
    player = game.player

    on_line = add_enemy(game, player.rect.centerx + 48, player.rect.centery)
    on_line.rect.center = (player.rect.centerx + 60, player.rect.centery)
    off_line = add_enemy(game, player.rect.centerx + 150, player.rect.centery - 80)
    off_line.rect.center = (player.rect.centerx + 160, player.rect.centery - 80)
    behind = add_enemy(game, player.rect.centerx - 100, player.rect.centery)
    behind.rect.center = (player.rect.centerx - 90, player.rect.centery)
    game.enemy_manager.rebuild_grid()
    railgun.last_attack_time = -10_000

    railgun.update(game)
    assert on_line in railgun.hit_enemies
    assert off_line not in railgun.hit_enemies
    assert behind not in railgun.hit_enemies


def test_railgun_second_beam_on_max_level():
    game = Game()
    railgun = make_railgun_arena(game)
    player = game.player
    railgun.level = railgun.max_level

    first = add_enemy(game, player.rect.centerx + 100, player.rect.centery)
    second = add_enemy(game, player.rect.centerx + 70, player.rect.centery - 70)
    # Точные центры: лучи должны пройти через центры врагов
    first.rect.center = (player.rect.centerx + 100, player.rect.centery)
    second.rect.center = (player.rect.centerx + 70, player.rect.centery - 70)
    game.enemy_manager.rebuild_grid()
    railgun.last_attack_time = -10_000

    railgun.update(game)
    assert len(railgun.active_beams) == 2
    assert first in railgun.hit_enemies
    assert second in railgun.hit_enemies


def test_railgun_does_not_fire_without_enemies():
    game = Game()
    railgun = make_railgun_arena(game)
    railgun.last_attack_time = -10_000

    railgun.update(game)
    assert not railgun.active_beams
    assert not railgun.hit_enemies
