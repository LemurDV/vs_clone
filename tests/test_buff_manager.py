from unittest.mock import patch

import pygame
import pytest

from entities.enemies import BatEnemy
from game import Game
from settings import POWER_ORB_TYPES
from systems.buff_manager import BuffManager
from weapons.magic_bullet_weapon import MagicBulletWeapon


def _orb(orb_id):
    return POWER_ORB_TYPES[orb_id]


def test_no_buffs_multipliers_are_one():
    game = Game()
    buffs = game.player.buffs
    assert buffs.damage_multiplier() == 1.0
    assert buffs.cooldown_multiplier() == 1.0
    assert buffs.speed_multiplier() == 1.0
    assert buffs.active == []


def test_activate_gives_multiplier():
    buffs = BuffManager()
    buffs.activate(_orb("power"), game_time=0)
    assert buffs.damage_multiplier() == 2.0
    assert buffs.cooldown_multiplier() == 1.0
    assert buffs.speed_multiplier() == 1.0


def test_reactivate_refreshes_timer_without_stacking():
    buffs = BuffManager()
    buffs.activate(_orb("power"), game_time=0)
    # Повторный подбор через половину длительности
    buffs.activate(_orb("power"), game_time=15_000)
    assert len(buffs.buffs) == 1
    assert buffs.damage_multiplier() == 2.0
    buff = buffs.active[0]
    assert buff.end_time == 45_000  # 15_000 + 30_000, без стака


def test_buff_expires_after_duration():
    buffs = BuffManager()
    buffs.activate(_orb("power"), game_time=0)
    buffs.update(29_999)
    assert buffs.damage_multiplier() == 2.0
    buffs.update(30_000)
    assert buffs.damage_multiplier() == 1.0
    assert buffs.active == []


def test_buff_timer_uses_game_time_not_wall_clock():
    """Пауза (замороженный game_time) не тратит длительность баффа"""
    buffs = BuffManager()
    buffs.activate(_orb("power"), game_time=1_000)
    # Сколько угодно реального времени (wall clock) спустя - game_time
    # стоит на месте, бафф жив
    buffs.update(1_000)
    assert buffs.damage_multiplier() == 2.0


def test_different_buffs_coexist_and_multiply():
    buffs = BuffManager()
    buffs.activate(_orb("power"), game_time=0)
    buffs.activate(_orb("haste"), game_time=0)
    buffs.activate(_orb("speed"), game_time=0)
    assert buffs.damage_multiplier() == 2.0
    assert buffs.cooldown_multiplier() == 0.5
    assert buffs.speed_multiplier() == 1.3
    assert len(buffs.active) == 3


def test_instant_orbs_do_not_create_buffs():
    buffs = BuffManager()
    buffs.activate(_orb("magnetism"), game_time=0)
    buffs.activate(_orb("bomb"), game_time=0)
    assert buffs.active == []
    assert buffs.damage_multiplier() == 1.0


def test_weapon_cooldown_choke_point():
    """Ярость ускоряет атаки: кулдаун оружия делится надвое"""
    game = Game()
    player = game.player
    weapon = MagicBulletWeapon()
    player.add_weapon(weapon)
    weapon.last_attack_time = 1_000

    # Без баффа: откат 1000 мс, на 1500 мс атаковать рано
    with patch.object(pygame.time, "get_ticks", return_value=1_500):
        assert not weapon.can_attack()
    with patch.object(pygame.time, "get_ticks", return_value=2_100):
        assert weapon.can_attack()

    # С баффом ярости: откат 500 мс
    player.buffs.activate(_orb("haste"), game_time=0)
    with patch.object(pygame.time, "get_ticks", return_value=1_600):
        assert weapon.can_attack()


def test_damage_multiplier_in_collision_system():
    """Сила удваивает урон в точке применения (до крита)"""
    game = Game()
    player = game.player
    assert player.critical_chance == 0.0  # крит не мешает арифметике
    enemy = BatEnemy(x=500, y=500)
    full_health = enemy.health

    game.collision_system.deal_damage(enemy, 10)
    assert enemy.health == full_health - 10

    player.buffs.activate(_orb("power"), game_time=0)
    enemy.health = full_health
    game.collision_system.deal_damage(enemy, 10)
    assert enemy.health == full_health - 20


def test_speed_multiplier_in_handle_input(monkeypatch):
    """Сфера скорости увеличивает дистанцию движения за кадр"""
    game = Game()
    player = game.player
    pressed = {key: False for key in (
        pygame.K_w, pygame.K_UP, pygame.K_s, pygame.K_DOWN,
        pygame.K_a, pygame.K_LEFT, pygame.K_d, pygame.K_RIGHT,
    )}

    def fake_get_pressed():
        return {**pressed, pygame.K_d: True}

    monkeypatch.setattr(pygame.key, "get_pressed", fake_get_pressed)

    # x - float-позиция без целочисленного округления rect
    start_x = player.x
    player.handle_input()
    base_dx = player.x - start_x

    player.x = start_x
    player.buffs.activate(_orb("speed"), game_time=0)
    player.handle_input()
    buffed_dx = player.x - start_x

    assert buffed_dx == pytest.approx(base_dx * 1.3)
