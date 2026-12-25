import pygame

from game import Game
from upgrades import (
    DamageUpgrade,
    LaserBeamUpgrade,
    LightningBallUpgrade,
    MagicBulletUpgrade,
    RingOfFireUpgrade,
    ScytheUpgrade,
)
from upgrades.weapons import AxeUpgrade
from weapons.ring_of_fire_weapon import RingOfFireWeapon
from weapons.scythe import ScytheWeapon


def test_base_descriptions_for_new_weapons():
    game = Game()
    game.player.weapons.clear()

    for upgrade, expected in [
        (RingOfFireUpgrade(), "по площади"),
        (ScytheUpgrade(), "по площади"),
        (MagicBulletUpgrade(), "пули"),
        (LightningBallUpgrade(), "радиус пульса"),
        (LaserBeamUpgrade(), "луч"),
        (AxeUpgrade(), "топор"),
    ]:
        description = upgrade.get_description_for(game.player)
        assert expected in description, f"{upgrade.name}: {description}"
        assert f"Урон {upgrade.weapon_class().damage}" in description, (
            description
        )


def test_level_up_descriptions_show_next_values():
    game = Game()

    aura = RingOfFireWeapon()
    game.player.add_weapon(aura)
    description = RingOfFireUpgrade().get_description_for(game.player)
    assert f"Урон {aura.damage + 2}" in description
    assert f"радиус {aura.radius + 8}" in description

    scythe = ScytheWeapon()
    game.player.add_weapon(scythe)
    description = ScytheUpgrade().get_description_for(game.player)
    assert f"Урон {scythe.damage + 1}" in description
    assert f"радиус {scythe.attack_range + 10}" in description


def test_passive_descriptions_stay_static():
    game = Game()
    assert (
        DamageUpgrade().get_description_for(game.player)
        == "Увеличивает базовый урон на 1"
    )


def test_upgrade_menu_shows_dynamic_descriptions():
    game = Game()
    screen = pygame.display.get_surface()

    game.request_upgrade_menu()
    assert game.game_paused
    game.upgrade_menu.draw(screen)
    cards = game.upgrade_menu.options
    assert len(cards) == 3
    assert all(card.description for card in cards)

    game.upgrade_menu.select_option(0)
    assert not game.game_paused
