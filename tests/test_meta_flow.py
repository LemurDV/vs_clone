import pygame

from game import Game
from meta.characters import CHARACTERS
from meta.save import MetaSave
from ui.character_menu import CharacterMenu
from ui.skill_tree_menu import SkillTreeMenu
from ui.start_menu import StartMenu


def test_start_menu_builds_and_draws(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)

    assert len(menu.buttons) == 2
    menu.draw(pygame.display.get_surface())


def test_skill_tree_buys_and_disables(tmp_path, monkeypatch):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    tree = SkillTreeMenu(meta)
    tree.draw(pygame.display.get_surface())

    assert not tree.buttons[0].disabled  # 50 <= 1000
    meta.gold = 10
    tree._build_buttons()
    assert tree.buttons[0].disabled  # не хватает золота

    meta.gold = 1000
    tree._build_buttons()
    tree._buy("base_damage")
    tree._buy("base_health")
    assert meta.meta_level("base_damage") == 1
    assert meta.meta_level("base_health") == 1
    assert meta.gold == 1000 - 75 - 50


def test_character_selection(tmp_path):
    menu = CharacterMenu()
    menu.draw(pygame.display.get_surface())
    menu._select(CHARACTERS[2])

    assert menu.result is CHARACTERS[2]


def test_run_uses_character_weapon_and_meta(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    meta.meta_levels = {"base_damage": 1, "base_health": 1}
    game = Game(character=CHARACTERS[2], meta_save=meta)

    assert "scythe" in game.player.weapons
    assert game.player.base_damage > 5
    assert game.player.max_health == 110


def test_death_ends_run_and_banks_gold(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(1000)
    game = Game(character=CHARACTERS[2], meta_save=meta)

    game.player.coins = 55
    game.player.take_damage(10**9)
    assert not game.player.active
    game.run()  # цикл завершается сразу после смерти
    assert game.player_died

    meta.bank_gold(game.player.coins)
    meta.save()
    assert MetaSave(path).gold == 1000 + 55


def test_every_character_gets_own_starting_weapon(tmp_path):
    for character in CHARACTERS:
        game = Game(character=character)
        weapon_names = list(game.player.weapons)
        assert weapon_names == [character.weapon_class().name], character.id
