import pygame

from entities.enemies import BatEnemy
from game import Game
from upgrades import VampireUpgrade
from weapons.ring_of_fire_weapon import RingOfFireWeapon


def make_game_with_ring_and_enemies(count=200):
    game = Game()
    game.player.weapons.clear()
    game.player.add_weapon(RingOfFireWeapon())
    # Пассивка - чтобы табличка HUD рисовалась с секцией пассивок
    game.player.add_upgrade(VampireUpgrade())

    for i in range(count):
        enemy = BatEnemy(x=250 + (i % 20) * 30, y=200 + (i // 20) * 30)
        enemy.health = 4
        enemy.max_health = 4
        game.enemy_manager.enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return game


def test_kills_equal_drops_and_cache_consistent():
    game = make_game_with_ring_and_enemies()
    drops = 0
    original_drop = game.loot_manager.drop_from_enemy

    def counting_drop(enemy, g):
        nonlocal drops
        drops += 1
        original_drop(enemy, g)

    game.loot_manager.drop_from_enemy = counting_drop

    for _ in range(120):
        game.update()
        game.draw()

    enemies = game.enemy_manager.enemies
    active_count = sum(1 for e in enemies if e.active)
    game.enemy_manager.refresh_active()

    assert game.enemies_killed == drops, "Двойная смерть!"
    assert len(game.enemy_manager.active_enemies) == active_count
    assert all(e in enemies for e in game.enemy_manager.active_enemies)


def test_level_up_opens_menu_and_applies_upgrade():
    game = make_game_with_ring_and_enemies(count=10)
    game.player.experience = game.player.experience_needed
    game.update()

    assert game.game_paused
    assert game.upgrade_menu.active and game.upgrade_menu.options
    chosen = game.upgrade_menu.options[0]
    game.upgrade_menu.select_option(0)

    assert not game.game_paused
    assert not game.player.waiting_for_upgrade
    assert chosen in game.player.upgrades


def test_element_menu_opens_by_l_key():
    game = make_game_with_ring_and_enemies(count=5)
    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_l)
    pygame.event.post(event)
    game.handle_events()

    assert game.game_paused and game.element_menu.active
    game.element_menu.select_option(0)
    assert not game.game_paused
