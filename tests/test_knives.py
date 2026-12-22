import pygame
import pytest

from entities.enemies import BatEnemy
from game import Game
from settings import (
    KNIVES_MAX_PROJECTILES,
    KNIVES_MULTIPLIER_COOLDOWN,
    KNIVES_MULTIPLIER_DAMAGE,
)
from upgrades.weapons import KnifeUpgrade
from weapons.knife_weapon import KNIFE_DIRECTIONS, KnifeWeapon


def make_arena_with_row_of_enemies(game):
    knives = KnifeWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(knives)

    enemies = []
    for i in range(5):
        enemy = BatEnemy(x=480 + i * 30, y=300)
        enemy.health = 10
        enemy.max_health = 10
        game.enemy_manager.enemies.append(enemy)
        enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return knives, enemies


def test_knife_throws_pierces_and_despawns():
    game = Game()
    knives, _ = make_arena_with_row_of_enemies(game)

    knives.last_attack_time = -10_000  # бросок сразу
    knives.update(game)
    assert len(knives.projectiles) == 1

    hit_ids = set()
    for _ in range(100):
        knives.update(game)
        for enemy in list(knives.hit_enemies):
            hit_ids.add(id(enemy))
        if not knives.projectiles:
            break
    assert len(hit_ids) >= 3, "Нож не пробил ряд врагов"

    for _ in range(100):
        knives.update(game)
        if not knives.projectiles:
            break
    assert not knives.projectiles, "Нож не исчез на максимальной дистанции"


def test_knife_thrown_even_without_enemies():
    game = Game()
    knives, _ = make_arena_with_row_of_enemies(game)
    game.enemy_manager.enemies.clear()

    knives.last_attack_time = -10_000
    knives.update(game)
    assert len(knives.projectiles) == 1


def test_knife_directions_are_fixed_compass():
    game = Game()
    knives, _ = make_arena_with_row_of_enemies(game)
    knives.max_projectiles = 5

    knives.last_attack_time = -10_000
    knives.update(game)
    assert len(knives.projectiles) == 5
    for index, knife in enumerate(knives.projectiles):
        dx, dy = KNIFE_DIRECTIONS[index]
        assert knife.velocity_x == pytest.approx(dx * knives.knife_speed)
        assert knife.velocity_y == pytest.approx(dy * knives.knife_speed)

    # Порядок фиксирован: первый нож летит на восток, пятый - на СВ
    east, west, north, south, northeast = knives.projectiles
    assert east.velocity_x > 0 and east.velocity_y == pytest.approx(0)
    assert west.velocity_x < 0 and west.velocity_y == pytest.approx(0)
    assert north.velocity_y < 0 and north.velocity_x == pytest.approx(0)
    assert south.velocity_y > 0 and south.velocity_x == pytest.approx(0)
    assert northeast.velocity_x > 0 and northeast.velocity_y < 0


def test_knife_does_not_home():
    game = Game()
    knives, enemies = make_arena_with_row_of_enemies(game)

    knives.last_attack_time = -10_000
    knives.update(game)
    knife = knives.projectiles[0]
    velocity = (knife.velocity_x, knife.velocity_y)

    # Враг уходит в сторону после броска - нож не доворачивает
    enemies[0].move(0, 60)
    for _ in range(30):
        knives.update(game)

    assert (knife.velocity_x, knife.velocity_y) == velocity


def test_knife_damage_applied_through_collision_system():
    game = Game()
    knives, enemies = make_arena_with_row_of_enemies(game)

    knives.last_attack_time = -10_000
    for _ in range(150):
        knives.update(game)

    game.collision_system.update()
    damaged = [e for e in enemies if e.health < 10]
    assert damaged, "Урон не был нанесён"


def test_knife_level_up():
    game = Game()
    knives, _ = make_arena_with_row_of_enemies(game)

    # Уровень оружия после апгрейда чётный (2-й) - добавляется нож
    knives.level_up()
    assert knives.damage == 3 + KNIVES_MULTIPLIER_DAMAGE
    assert knives.max_projectiles == 2

    knives.level_up()
    assert knives.max_projectiles == 2  # 3-й уровень - без нового ножа

    for _ in range(10):
        knives.level_up()
    assert knives.max_projectiles == KNIVES_MAX_PROJECTILES
    assert knives.cooldown == 300  # минимум кулдауна


def test_knife_descriptions():
    game = Game()
    owned_description = KnifeUpgrade().get_description_for(game.player)
    assert "Урон" in owned_description

    game.player.weapons.clear()
    new_description = KnifeUpgrade().get_description_for(game.player)
    assert "нож" in new_description
    assert "пробивает" in new_description


def test_knife_draw_does_not_crash():
    game = Game()
    knives, _ = make_arena_with_row_of_enemies(game)
    knives.last_attack_time = -10_000
    knives.update(game)
    knives.draw(pygame.display.get_surface(), game.camera)
