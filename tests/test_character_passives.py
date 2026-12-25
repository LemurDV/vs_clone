import pygame
import pytest

from entities.enemies import SlimeEnemy
from game import Game
from meta.characters import CHARACTERS, CHARACTERS_LEGACY, Character


def character_by_id(character_id):
    return next(c for c in CHARACTERS if c.id == character_id)


def test_barbarian_hits_harder_crits_bigger_and_is_tanky():
    game = Game(character=character_by_id("barbarian"))
    player = game.player

    assert player.base_damage == pytest.approx(3.5)  # 2.5 + 1.0
    assert player.critical_damage == pytest.approx(1.8)  # 1.5 + 0.3
    assert player.max_health == 115  # 100 + 15
    assert player.health == 115  # входит в забег полным
    assert player.hp_regen == 1  # регенерация, которой по умолчанию нет
    assert player.speed == pytest.approx(1.8)  # 2 - 0.2


def test_rogue_crits_more_and_is_nimble():
    game = Game(character=character_by_id("rogue"))
    player = game.player

    assert player.critical_chance == pytest.approx(0.1)
    assert player.crit_vampire == 1  # крит лечит 1 HP
    assert player.speed == pytest.approx(2.4)  # 2 + 0.4
    assert player.magnet_radius == 75  # 50 + 25
    assert player.coin_multiplier == pytest.approx(1.1)
    assert player.base_damage == pytest.approx(2.5)


def test_rogue_heals_on_critical_hits():
    game = Game(character=character_by_id("rogue"))
    player = game.player
    enemy = SlimeEnemy(player.rect.centerx + 10, player.rect.centery)

    player.take_damage(5)
    health_before = player.health

    # 100% шанс крита: каждый удар лечит crit_vampire
    player.critical_chance = 1.0
    game.collision_system.deal_damage(enemy, damage=10)
    assert player.health == health_before + player.crit_vampire

    # Без крита лечения нет
    player.critical_chance = 0.0
    game.collision_system.deal_damage(enemy, damage=10)
    assert player.health == health_before + player.crit_vampire


def test_others_do_not_heal_on_critical_hits():
    game = Game(character=character_by_id("barbarian"))
    player = game.player

    assert player.crit_vampire == 0

    player.take_damage(5)
    player.critical_chance = 1.0
    enemy = SlimeEnemy(player.rect.centerx + 10, player.rect.centery)
    game.collision_system.deal_damage(enemy, damage=10)

    assert player.health == player.max_health - 5  # лечения не было


def test_wizard_casts_faster_and_grows_faster():
    game = Game(character=character_by_id("wizard"))
    player = game.player

    assert player.cooldown_multiplier == pytest.approx(0.9)  # -10% откатов
    assert player.exp_boost == pytest.approx(1.2)  # +20% опыта
    assert player.size_multiplier == pytest.approx(1.1)


def test_necromancer_lives_off_kills_but_is_frail():
    game = Game(character=character_by_id("necromancer"))
    player = game.player

    assert player.vampire == 1  # лечение за каждого поражённого врага
    assert player.max_health == 90  # 100 - 10
    assert player.health == 90  # входит в забег с уменьшенным запасом
    assert player.magnet_radius == 65  # 50 + 15: души тянутся к хозяину


def test_cryomancer_is_tanky_with_bigger_aura():
    game = Game(character=character_by_id("cryomancer"))
    player = game.player

    assert player.size_multiplier == pytest.approx(1.25)  # 1 + 0.25
    assert player.max_health == 120  # 100 + 20
    assert player.health == 120  # входит в забег полным
    assert player.hp_regen == 1
    assert player.speed == pytest.approx(1.7)  # 2 - 0.3
    assert player.magnet_radius == 60  # 50 + 10


def test_artificer_stacks_beams_and_casts_faster():
    game = Game(character=character_by_id("artificer"))
    player = game.player

    assert player.cooldown_multiplier == pytest.approx(0.85)  # -15% откатов
    assert player.bonus_projectiles == 1  # +1 луч в залпе
    assert player.speed == pytest.approx(2.2)  # 2 + 0.2
    assert player.max_health == 90  # 100 - 10
    assert player.health == 90  # входит в забег с уменьшенным запасом
    assert player.critical_chance == pytest.approx(0.05)


def test_legacy_characters_have_no_bonuses():
    for character in CHARACTERS_LEGACY:
        game = Game(character=character)
        player = game.player

        assert player.base_damage == pytest.approx(2.5)
        assert player.critical_chance == 0.0
        assert player.critical_damage == pytest.approx(1.5)
        assert player.cooldown_multiplier == pytest.approx(1.0)
        assert player.max_health == 100
        assert player.speed == pytest.approx(2)
        assert player.hp_regen == 0


def test_player_sprite_comes_from_character():
    for character_id in (
        "barbarian", "rogue", "wizard", "necromancer", "cryomancer", "artificer",
    ):
        game = Game(character=character_by_id(character_id))
        # Спрайт героя загрузился в игровой размер
        assert game.player.sprite.get_size() == (40, 50)


def test_start_menu_shows_portraits_and_description(tmp_path):
    from meta.save import MetaSave
    from ui.start_menu import StartMenu

    menu = StartMenu(MetaSave(str(tmp_path / "meta_save.json")))

    character_buttons = menu.buttons[: len(CHARACTERS)]
    for button, character in zip(character_buttons, CHARACTERS):
        assert button.icon is not None
        assert button.icon.get_size() == (24, 30)

    # Описание выбранного героя рисуется под рядом портретов
    menu.draw(pygame.display.get_surface())


def test_character_fields_have_defaults():
    # Новый герой без явных полей: без бонусов, спрайт-фолбэк
    character = Character(id="test", name="Тест", description="desc")

    assert character.sprite_path == "assets/characters/wizard.jpg"
    assert character.innate_bonuses == {}
