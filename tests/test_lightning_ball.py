import math

import pygame
import pytest

from entities.enemies import BatEnemy
from game import Game
from upgrades.weapons import LightningBallUpgrade
from weapons.lightning_ball_weapon import LightningBallWeapon
from weapons.types.lightning_ball_projectile import LightningBallProjectile


@pytest.fixture(autouse=True)
def straight_throw(monkeypatch):
    """Направление выстрела детерминировано: угол 0 - шар летит вправо"""
    monkeypatch.setattr(
        "weapons.lightning_ball_weapon.random.uniform", lambda a, b: 0.0
    )


def make_arena_with_row_of_enemies(game):
    ball_weapon = LightningBallWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(ball_weapon)

    enemies = []
    for i in range(5):
        enemy = BatEnemy(x=460 + i * 30, y=300)
        enemy.health = 10
        enemy.max_health = 10
        game.enemy_manager.enemies.append(enemy)
        enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return ball_weapon, enemies


def test_ball_does_not_home():
    game = Game()
    ball_weapon, enemies = make_arena_with_row_of_enemies(game)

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
    ball_weapon, _ = make_arena_with_row_of_enemies(game)
    game.enemy_manager.enemies.clear()
    game.enemy_manager.rebuild_grid()

    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)
    assert len(ball_weapon.projectiles) == 1  # стреляет и без врагов

    ball = ball_weapon.projectiles[0]
    for _ in range(int(ball_weapon.max_distance / ball_weapon.ball_speed)):
        ball_weapon.update(game)
    assert not ball_weapon.projectiles, "Шар не погас на максимальной дистанции"


def test_ball_hits_and_chains_through_collision_system():
    game = Game()
    ball_weapon, enemies = make_arena_with_row_of_enemies(game)

    ball_weapon.last_attack_time = -10_000
    for _ in range(150):
        ball_weapon.update(game)

    game.collision_system.update()
    damaged = [e for e in enemies if e.health < 10]
    assert damaged, "Урон не был нанесён"


def test_ball_directions_are_random(monkeypatch):
    game = Game()
    ball_weapon, _ = make_arena_with_row_of_enemies(game)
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


def test_ball_level_up_descriptions():
    game = Game()
    owned_description = LightningBallUpgrade().get_description_for(game.player)
    assert "Урон" in owned_description

    game.player.weapons.clear()
    new_description = LightningBallUpgrade().get_description_for(game.player)
    assert "цепная" in new_description


def test_ball_draw_does_not_crash():
    game = Game()
    ball_weapon, _ = make_arena_with_row_of_enemies(game)
    ball_weapon.last_attack_time = -10_000
    ball_weapon.update(game)
    ball_weapon.draw(pygame.display.get_surface(), game.camera)
