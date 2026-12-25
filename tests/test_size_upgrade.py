import pygame

from entities.enemies import BatEnemy
from game import Game
from upgrades import SizeUpgrade
from weapons.axe_weapon import AxeWeapon
from weapons.laser_beam_weapon import LaserBeamWeapon
from weapons.magic_bullet_weapon import MagicBulletWeapon
from weapons.ring_of_fire_weapon import RingOfFireWeapon
from weapons.scythe import ScytheWeapon


def test_size_upgrade_scales_all_weapons():
    game = Game()
    player = game.player
    aura = RingOfFireWeapon()
    scythe = ScytheWeapon()
    laser = LaserBeamWeapon()
    player.add_weapon(aura)
    player.add_weapon(scythe)
    player.add_weapon(laser)

    aura_radius = aura.radius
    scythe_range = scythe.attack_range
    laser_length = laser.beam_length
    laser_width = laser.beam_width

    player.add_upgrade(SizeUpgrade())

    assert aura.radius == int(aura_radius * 1.15)
    assert scythe.attack_range == int(scythe_range * 1.15)
    assert laser.beam_length == int(laser_length * 1.15)
    assert laser.beam_width == max(1, int(laser_width * 1.15))
    assert player.size_multiplier > 1.0


def test_new_weapon_gets_accumulated_size_multiplier():
    game = Game()
    player = game.player
    player.add_upgrade(SizeUpgrade())

    aura = RingOfFireWeapon()
    base_radius = RingOfFireWeapon().radius
    player.add_weapon(aura)

    assert aura.radius == int(base_radius * 1.15)


def test_size_upgrade_scales_bullets_and_axe():
    game = Game()
    player = game.player
    bullet_weapon = MagicBulletWeapon()
    axe_weapon = AxeWeapon()
    player.add_weapon(bullet_weapon)
    player.add_weapon(axe_weapon)
    player.add_upgrade(SizeUpgrade())

    # Враг перед игроком, чтобы было куда стрелять
    enemy = BatEnemy(x=player.rect.centerx + 100, y=player.rect.centery)
    game.enemy_manager.enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    bullet_weapon.last_attack_time = -10_000
    bullet_weapon.update(game)
    assert bullet_weapon.projectiles
    base_bullet_radius = 7
    assert bullet_weapon.projectiles[0].radius == int(base_bullet_radius * 1.15)

    axe_weapon.last_attack_time = -10_000
    axe_weapon.update(game)
    base_axe_range = AxeWeapon().attack_range
    assert axe_weapon.attack_range == int(base_axe_range * 1.15)


def test_size_upgrade_draw_does_not_crash():
    game = Game()
    player = game.player
    player.add_weapon(ScytheWeapon())
    player.add_weapon(LaserBeamWeapon())
    player.add_weapon(MagicBulletWeapon())
    player.add_upgrade(SizeUpgrade())

    enemy = BatEnemy(x=player.rect.centerx + 100, y=player.rect.centery)
    game.enemy_manager.enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    for weapon in player.weapons.values():
        weapon.last_attack_time = -10_000
        weapon.update(game)

    game.update()
    game.draw()
