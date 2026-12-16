import pygame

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
    for i in range(5):
        enemy = BatEnemy(x=460 + i * 30, y=300)
        enemy.health = 10
        enemy.max_health = 10
        game.enemy_manager.enemies.append(enemy)
        enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return axe, enemies


def test_axe_throws_pierces_and_returns():
    game = Game()
    axe, enemies = make_arena_with_row_of_enemies(game)

    axe.last_attack_time = -10_000  # выстрел сразу
    axe.update(game)
    assert len(axe.projectiles) == 1

    hit_ids = set()
    for _ in range(100):
        axe.update(game)
        for enemy in list(axe.hit_enemies):
            hit_ids.add(id(enemy))
        if axe.projectiles and axe.projectiles[0].state == 1:
            break
    assert len(hit_ids) >= 3, "Топор не пробил ряд врагов"

    for _ in range(200):
        axe.update(game)
        if not axe.projectiles:
            break
    assert not axe.projectiles, "Топор не вернулся к хозяину"


def test_axe_damage_applied_through_collision_system():
    game = Game()
    axe, enemies = make_arena_with_row_of_enemies(game)

    axe.last_attack_time = -10_000
    for _ in range(150):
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
    assert "метательный топор" in new_description
    assert "пробивает" in new_description


def test_axe_level_up():
    game = Game()
    axe, _ = make_arena_with_row_of_enemies(game)
    axes_before = axe.max_projectiles
    distance_before = axe.max_distance

    axe.level_up()
    assert axe.damage == 6 + 3
    assert axe.max_distance == distance_before + AXE_MULTIPLIER_RANGE
    if axe.level % 2 == 0:
        assert axe.max_projectiles == axes_before + 1


def test_axe_draw_does_not_crash():
    game = Game()
    axe, _ = make_arena_with_row_of_enemies(game)
    axe.last_attack_time = -10_000
    axe.update(game)
    axe.draw(pygame.display.get_surface(), game.camera)
