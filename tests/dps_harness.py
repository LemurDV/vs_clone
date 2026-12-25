"""Харнесс замера DPS оружий: детерминированная симуляция боя.

Два стандартных сценария распределения целей (DPS нельзя мерить одним
числом - он зависит от того, сколько целей рядом):

- ``focus`` - один манекен в 40px к востоку: соло-урон оружия;
- ``swarm`` - 12 манекенов кольцом r=45: площадный урон.

Правила честности: крит выключен, элементы не прокачаны (DoT нет),
спавн не запускается (враги расставлены вручную), время - управляемый
фейковый тик, ГСЧ засеян. Замер - только прямые удары оружия:
``weapon.update`` (детекция/снаряды) + ``CollisionSystem.update``
(применение урона), без апдейта врагов и прочих систем.
"""

import math
import random

import pygame
import pytest

from entities.enemies import BatEnemy
from game import Game


FRAME_MS = 1000 // 60
SEED = 20260101

# Игрок стартует в центре экрана (400, 300)
PLAYER_X = 400
PLAYER_Y = 300

# 40px к востоку: в досягаемости всех оружий 1 уровня
# (аура 50, топор за мёртвой зоной 35, шар пульс 60, лазер 75)
FOCUS_DUMMY = [(PLAYER_X + 40, PLAYER_Y)]

# Кольцо 12 манекенов на r=45: аура покрывает (50), топор за мёртвой
# зоной, шар пульсует по всем; офсет 15° чтобы границы конусов/секторов
# проходили между манекенами
SWARM_RING_RADIUS = 45
SWARM_COUNT = 12


def swarm_dummies() -> list[tuple[int, int]]:
    """12 манекенов кольцом вокруг игрока"""
    positions = []
    for index in range(SWARM_COUNT):
        angle = math.pi / 12 + index * 2 * math.pi / SWARM_COUNT
        x = PLAYER_X + SWARM_RING_RADIUS * math.cos(angle)
        y = PLAYER_Y + SWARM_RING_RADIUS * math.sin(angle)
        positions.append((round(x), round(y)))
    return positions


class DamageDummy(BatEnemy):
    """Манекен: копит полученный урон, не умирает"""

    def __init__(self, x, y):
        super().__init__(x=x, y=y)
        self.health = 10**9
        self.max_health = 10**9
        self.damage_taken = 0
        self.hit_count = 0

    def take_damage(self, amount, game, is_critical=False, color=None):
        self.damage_taken += amount
        self.hit_count += 1
        # Здоровье не трогаем: манекен бессмертен, частицы не нужны


class FakeClock:
    """Управляемое время вместо pygame.time.get_ticks"""

    def __init__(self, start=10_000):
        self.now = start

    def advance(self, ms):
        self.now += ms

    def __call__(self):
        return self.now


def measure_dps(monkeypatch, weapon, positions, seconds=10) -> dict:
    """Прогнать оружие по расстановке манекенов, вернуть метрики.

    Возвращает dict: dps, total_damage, hits, targets, ticks.
    Оружие передаётся уже созданным (уровень 1).
    """
    clock = FakeClock()
    monkeypatch.setattr(pygame.time, "get_ticks", clock)
    random.seed(SEED)

    game = Game()
    game.player.weapons.clear()
    # Крит и элементы выключены: чистый базовый урон оружия
    game.player.critical_chance = 0.0
    weapon.owner = game.player
    weapon.last_attack_time = -10_000
    game.player.add_weapon(weapon)

    dummies = []
    for x, y in positions:
        dummy = DamageDummy(x=x, y=y)
        # Конструктор врага задаёт не центр: выравниваем центр по точке
        dummy.rect.center = (x, y)
        game.enemy_manager.enemies.append(dummy)
        dummies.append(dummy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    for _ in range(seconds * 60):
        clock.advance(FRAME_MS)
        weapon.update(game)
        game.collision_system.update()

    total = sum(dummy.damage_taken for dummy in dummies)
    hits = sum(dummy.hit_count for dummy in dummies)
    return {
        "dps": total / seconds,
        "total_damage": total,
        "hits": hits,
        "targets": sum(1 for d in dummies if d.hit_count > 0),
        "ticks": seconds * 60,
    }


@pytest.fixture
def dps_arena(monkeypatch):
    """Замер DPS: measure_dps(monkeypatch, weapon, positions)"""

    def run(weapon, positions, seconds=10):
        return measure_dps(monkeypatch, weapon, positions, seconds)

    return run


_BONUS_CACHE: int | None = None


def player_damage_bonus() -> int:
    """Бонус игрока к удару (weapon.get_damage() = damage + bonus // 2).

    Константа базовых статов - считается один раз и кэшируется.
    """
    global _BONUS_CACHE
    if _BONUS_CACHE is None:
        game = Game()
        _BONUS_CACHE = game.player.get_damage() // 2
    return _BONUS_CACHE
