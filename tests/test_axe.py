import pygame
import pytest

from entities.enemies import BatEnemy
from game import Game
from settings import AXE_MULTIPLIER_RANGE
from upgrades.weapons import AxeUpgrade
from weapons.axe_weapon import AxeWeapon


def make_arena_with_row_of_enemies(game):
    axe = AxeWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(axe)

    enemies = []
    for i in range(3):
        enemy = BatEnemy(x=445 + i * 30, y=300)
        enemy.health = 10
        enemy.max_health = 10
        game.enemy_manager.enemies.append(enemy)
        enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return axe, enemies


def test_axe_hits_sector_and_skips_dead_zone():
    game = Game()
    axe = AxeWeapon()
    game.player.weapons.clear()
    game.player.add_weapon(axe)

    in_sector = BatEnemy(x=460, y=300)   # центр в ~71 пкс вправо - в секторе
    dead_zone = BatEnemy(x=410, y=300)   # центр в ~22 пкс вправо - мёртвая зона
    behind = BatEnemy(x=330, y=300)      # ~71 пкс влево - за углом сектора
    too_far = BatEnemy(x=580, y=300)     # ~192 пкс вправо - вне радиуса
    enemies = [in_sector, dead_zone, behind, too_far]
    game.enemy_manager.enemies.extend(enemies)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    axe.last_attack_time = -10_000  # атака сразу
    axe.update(game)

    assert axe.is_attacking
    assert axe.hit_enemies == [in_sector], (
        "Топор должен бить только врагов в секторе за мёртвой зоной"
    )


def test_axe_no_attack_without_enemies():
    game = Game()
    axe, _ = make_arena_with_row_of_enemies(game)
    game.enemy_manager.enemies.clear()
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    axe.last_attack_time = -10_000
    axe.update(game)
    assert not axe.is_attacking
    assert not axe.hit_enemies


def test_axe_damage_applied_through_collision_system():
    game = Game()
    axe, enemies = make_arena_with_row_of_enemies(game)

    axe.last_attack_time = -10_000
    axe.update(game)

    game.collision_system.update()
    damaged = [e for e in enemies if e.health < 10]
    assert damaged, "Урон не был нанесён"


def test_axe_descriptions():
    game = Game()
    owned_description = AxeUpgrade().get_description_for(game.player)
    assert "Урон" in owned_description
    assert "откат" in owned_description

    game.player.weapons.clear()
    new_description = AxeUpgrade().get_description_for(game.player)
    assert "сектор" in new_description
    assert "мёртвой зон" in new_description


def test_axe_level_up():
    game = Game()
    axe, _ = make_arena_with_row_of_enemies(game)
    damage_before = axe.damage
    range_before = axe.attack_range
    cooldown_before = axe.cooldown

    assert axe.level_up()
    assert axe.damage == damage_before + 3
    assert axe.attack_range == range_before + AXE_MULTIPLIER_RANGE
    assert axe.cooldown == cooldown_before - 100

    # Пол 1200 мс
    axe.cooldown = 1250
    axe.level_up()
    assert axe.cooldown == 1200

    axe.level = axe.max_level
    assert not axe.level_up()


def test_axe_draw_does_not_crash():
    game = Game()
    axe, _ = make_arena_with_row_of_enemies(game)
    axe.last_attack_time = -10_000
    axe.update(game)
    axe.draw(pygame.display.get_surface(), game.camera)
