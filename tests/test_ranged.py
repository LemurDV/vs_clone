import pygame

from entities.enemies import BatEnemy, BigSlimeEnemy, CasterEnemy, SlimeEnemy
from entities.enemy_projectile import EnemyProjectile
from entities.enemy_rarity import Rarity
from game import Game
from settings import (
    ENEMY_PROJECTILE_MAX_DISTANCE,
    RANGED_ENEMY_EVERY,
    RANGED_SHOOT_RANGE,
)


def test_projectile_flies_straight_and_hits_player():
    game = Game()
    game.player.move(200, 0)  # игрок теперь на (600, 300)
    player_center = game.player.rect.center

    # Выстрел чуть левее игрока - снаряд летит направо и попадает
    projectile = EnemyProjectile(
        player_center[0] - 100,
        player_center[1],
        player_center[0],
        player_center[1],
        damage=10,
        speed=ENEMY_PROJECTILE_MAX_DISTANCE // 100,
        max_distance=ENEMY_PROJECTILE_MAX_DISTANCE,
        lifetime=3000,
    )
    health_before = game.player.health

    for _ in range(60):
        projectile.update(game)

    assert game.player.health == health_before - 10
    assert not projectile.active  # погас после попадания


def test_projectile_expires_at_max_distance():
    game = Game()
    projectile = EnemyProjectile(
        100,
        100,
        5000,
        300,
        damage=10,
        speed=4,
        max_distance=100,
        lifetime=10_000,
    )

    for _ in range(100):
        projectile.update(game)

    assert not projectile.active
    assert game.player.health == game.player.max_health  # игрок целый


def test_caster_always_approaches_and_shoots_in_range():
    game = Game()
    game.enemy_manager.enemies.clear()
    caster = CasterEnemy(0, 0)
    caster.x = game.player.rect.centerx + 400  # далеко, за радиусом стрельбы
    caster.rect.centerx = int(caster.x)
    game.enemy_manager.enemies.append(caster)

    caster.update(game)
    assert caster.x < game.player.rect.centerx + 400  # двигался к игроку

    # Игрок в радиусе стрельбы - кастер продолжает сближаться и стреляет
    game.player.move(
        caster.rect.centerx - 100 - game.player.rect.centerx,
        caster.rect.centery - game.player.rect.centery,
    )
    before = caster.x
    caster.update(game)
    assert caster.x < before  # не стоит на месте
    assert len(game.enemy_projectiles) == 1  # выстрелил

    # Кулдаун: второй выстрел не сразу
    caster.update(game)
    assert len(game.enemy_projectiles) == 1


def test_caster_keeps_contact_damage():
    game = Game()
    caster = CasterEnemy(400, 300)  # игрок на (400, 300)
    health_before = game.player.health

    caster.chase_and_attack(game.player)

    assert game.player.health < health_before


def test_every_tenth_spawn_is_ranged():
    game = Game()
    manager = game.enemy_manager

    for _ in range(RANGED_ENEMY_EVERY):
        manager.spawn_enemy(current_level=game.player.level, player=game.player)

    casters = [e for e in manager.enemies if isinstance(e, CasterEnemy)]
    assert len(casters) == 1


def test_big_slime_is_stronger_regular_mob():
    slime = SlimeEnemy(0, 0)
    bat = BatEnemy(0, 0)
    big = BigSlimeEnemy(0, 0)

    assert big.health > slime.health > 0
    assert big.health > bat.health
    assert big.damage > slime.damage


def test_big_slime_can_become_elite():
    big = BigSlimeEnemy(0, 0)
    base_health = big.health
    big.apply_elite(Rarity.EPIC)

    assert big.is_elite
    assert big.health > base_health


def test_draw_does_not_crash_with_ranged():
    game = Game()
    game.enemy_manager.enemies.clear()
    game.enemy_manager.enemies.append(CasterEnemy(400, 400))
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    caster = game.enemy_manager.enemies[0]
    caster.last_shot_time = -10_000
    caster.update(game)

    game.update()
    game.draw()
