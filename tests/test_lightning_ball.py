import math

import pygame
import pytest

from entities.enemies import BatEnemy
from game import Game
from settings import (
    LIGHTNING_BALL_MULTIPLIER_AOE,
    LIGHTNING_BALL_PULSE_INTERVAL,
)
from upgrades.weapons import LightningBallUpgrade
from weapons.lightning_ball_weapon import LightningBallWeapon


@pytest.fixture(autouse=True)
def straight_throw(monkeypatch):
    """Направление выстрела детерминировано: угол 0 - шар летит вправо"""
    monkeypatch.setattr(
        "weapons.lightning_ball_weapon.random.uniform", lambda a, b: 0.0
    )


@pytest.fixture(autouse=True)
def fake_time(monkeypatch):
    """Управляемое время для пульсов: не зависит от реального тика"""
    state = {"now": 10_000}
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: state["now"])
    return state


def make_arena_with_enemies_at(game, xs):
    """Шар и враги на линии y=300 (игрок в 400,300); шар летит вправо"""
    ball_weapon = LightningBallWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(ball_weapon)

    enemies = []
    for x in xs:
        enemy = BatEnemy(x=x, y=300)
        enemy.health = 10
        enemy.max_health = 10
        game.enemy_manager.enemies.append(enemy)
        enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return ball_weapon, enemies


def test_ball_does_not_home():
    game = Game()
    ball_weapon, enemies = make_arena_with_enemies_at(game, [460, 490, 520])

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)
    ball = ball_weapon.projectiles[0]
    velocity = (ball.velocity_x, ball.velocity_y)

    # Враг уходит в сторону после выстрела - шар не доворачивает
    enemies[0].move(0, 60)
    for _ in range(30):
        ball_weapon.update(game)

    assert (ball.velocity_x, ball.velocity_y) == velocity


def test_ball_flies_straight_and_expires():
    game = Game()
    ball_weapon, _ = make_arena_with_enemies_at(game, [])
    game.enemy_manager.enemies.clear()
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)
    assert len(ball_weapon.projectiles) == 1  # стреляет и без врагов

    ball = ball_weapon.projectiles[0]
    for _ in range(int(ball_weapon.max_distance / ball_weapon.ball_speed)):
        ball_weapon.update(game)
    assert not ball_weapon.projectiles, "Шар не погас на максимальной дистанции"


def test_ball_does_not_vanish_on_contact():
    game = Game()
    # Враги прямо на пути шара
    ball_weapon, _ = make_arena_with_enemies_at(game, [460, 490, 520])

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)

    # Шар пролетает сквозь врагов и не гаснет о них
    for _ in range(60):
        ball_weapon.update(game)
        assert ball_weapon.projectiles, "Шар погас, столкнувшись с врагом"


def test_ball_pulses_damage_all_nearby_with_cooldown(fake_time):
    game = Game()
    ball_weapon, enemies = make_arena_with_enemies_at(game, [420, 440, 460])

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)   # первый пульс - сразу при появлении

    game.collision_system.update()
    assert all(e.health < 10 for e in enemies), "Пульс не нанёс урон"
    # Дуга молнии от шара к каждому задетому врагу
    assert len(ball_weapon.lightning_effects) == len(enemies)

    # Вспышки гаснут за 3 кадра отрисовки
    for _ in range(4):
        ball_weapon.draw(pygame.display.get_surface(), game.camera)
    assert not ball_weapon.lightning_effects

    health_after_first = [e.health for e in enemies]

    # Меньше периода пульса - второй пульс ещё не наступил
    fake_time["now"] += LIGHTNING_BALL_PULSE_INTERVAL - 100
    ball_weapon.update(game)
    game.collision_system.update()
    assert [e.health for e in enemies] == health_after_first, (
        "Урон применён чаще кулдауна пульса"
    )

    # Ровно через период пульса шар бьёт снова
    fake_time["now"] += 100
    ball_weapon.update(game)
    game.collision_system.update()
    assert [
        e.health < h for e, h in zip(enemies, health_after_first)
    ], "Пульс не повторился"


def test_ball_pulses_only_nearby():
    game = Game()
    ball_weapon, (near, far) = make_arena_with_enemies_at(game, [440, 560])

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)

    game.collision_system.update()
    assert near.health < 10
    assert far.health == 10, "Пульс достал слишком далёкого врага"


def test_ball_directions_are_random(monkeypatch):
    game = Game()
    ball_weapon, _ = make_arena_with_enemies_at(game, [])

    ball_weapon.max_projectiles = 2

    angles = iter([0.0, math.pi])
    monkeypatch.setattr(
        "weapons.lightning_ball_weapon.random.uniform",
        lambda a, b: next(angles),
    )

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)
    assert len(ball_weapon.projectiles) == 2
    first, second = ball_weapon.projectiles
    assert first.velocity_x == -second.velocity_x
    assert first.velocity_y == pytest.approx(-second.velocity_y)


def test_ball_level_up():
    game = Game()
    ball_weapon = LightningBallWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(ball_weapon)

    damage_before = ball_weapon.damage
    cooldown_before = ball_weapon.cooldown

    ball_weapon.level_up()
    assert ball_weapon.damage == damage_before + 1
    assert ball_weapon.cooldown == cooldown_before - 50
    # Уровень 2 - чётный: радиус пульса вырос
    assert ball_weapon.aoe_radius == 60 + LIGHTNING_BALL_MULTIPLIER_AOE

    ball_weapon.level_up()
    assert ball_weapon.aoe_radius == 60 + LIGHTNING_BALL_MULTIPLIER_AOE


def test_ball_descriptions():
    game = Game()
    owned_description = LightningBallUpgrade().get_description_for(game.player)
    assert "Урон" in owned_description

    game.player.weapons.clear()
    new_description = LightningBallUpgrade().get_description_for(game.player)
    assert "радиус пульса" in new_description


def test_ball_draw_does_not_crash():
    game = Game()
    ball_weapon, _ = make_arena_with_enemies_at(game, [440])
    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)
    ball_weapon.draw(pygame.display.get_surface(), game.camera)
