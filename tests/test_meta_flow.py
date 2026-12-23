import pygame

from game import Game
from main import bank_run_results
from meta.characters import CHARACTERS
from meta.items import roll_item
from meta.save import MetaSave
from meta.weapons import get_starter_weapon
from ui.character_menu import CharacterMenu
from ui.skill_tree_menu import SkillTreeMenu
from ui.start_menu import StartMenu
from ui.weapon_menu import WeaponMenu
from weapons import AxeWeapon, MagicBulletWeapon, ScytheWeapon


def test_start_menu_builds_and_draws(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)

    # 4 персонажа + 7 оружий пула + подпись + 4 сложности + 3 действия
    # + подпись и 4 переключалки авторазбора
    assert len(menu.buttons) == 24
    menu.draw(pygame.display.get_surface())


def test_start_menu_locks_unowned_weapons(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)

    # Ряд оружий: индексы 4..10, куплен только дефолт (пульки)
    weapon_buttons = menu.buttons[4:11]
    assert not weapon_buttons[0].disabled  # пульки куплены
    assert all(button.disabled for button in weapon_buttons[1:])

    # После покупки оружие разблокируется
    meta.bank_gold(1000)
    meta.buy_weapon("aura")
    menu._build_buttons()
    assert not menu.buttons[5].disabled  # аура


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


def test_start_menu_selection_flow(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)
    menu.draw(pygame.display.get_surface())

    # Дефолтный выбор: первый герой, магические пульки, лёгкая сложность
    assert menu.selected_character is CHARACTERS[0]
    assert menu.selected_weapon.id == "magic_bullet"
    assert menu.selected_difficulty == 1

    menu._select_character(CHARACTERS[2])
    menu._select_weapon(get_starter_weapon("scythe"))
    menu._select_difficulty(3)
    menu._start_run()

    character, weapon_class, tier = menu.result
    assert character is CHARACTERS[2]
    assert weapon_class is ScytheWeapon
    assert tier == 3


def test_start_menu_has_four_difficulties(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)

    menu._select_difficulty(4)
    menu._start_run()
    assert menu.result[2] == 4


def test_bank_run_results_multiplies_by_tier(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    game = Game()
    game.player.coins = 100
    game.player.materials = {"scraps_common": 4}
    game.player.gems = {"fire": 2}
    item = roll_item("boots", "white", uid=1)
    game.player.run_inventory = [item]

    bank_run_results(meta, game, 3)   # Сложная: множитель 1.5

    assert meta.gold == 150
    assert meta.materials["scraps_common"] == 6
    # Самоцветы и предметы - без множителя
    assert meta.gems["fire"] == 2
    assert [saved.uid for saved in meta.inventory] == [1]


def test_difficulty_tier_applied_to_run(tmp_path):
    game = Game(difficulty_tier=3)

    assert game.enemy_manager.difficulty_tier == 3
    assert game.enemy_manager.health_multiplier == (
        game.enemy_manager.tier_data.health_start
    )
    assert game.enemy_manager.damage_multiplier == (
        game.enemy_manager.tier_data.damage_start
    )


def test_run_uses_selected_weapon_and_meta(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    meta.meta_levels = {"base_damage": 1, "base_health": 1}
    game = Game(
        character=CHARACTERS[2],
        weapon_class=get_starter_weapon("scythe").weapon_class,
        meta_save=meta,
    )

    assert "scythe" in game.player.weapons
    assert game.player.base_damage > 3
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


def test_every_character_can_take_any_owned_weapon(tmp_path):
    for character in CHARACTERS:
        game = Game(character=character, weapon_class=AxeWeapon)
        weapon_names = list(game.player.weapons)
        assert weapon_names == [AxeWeapon().name], character.id


def test_run_defaults_to_magic_bullet(tmp_path):
    game = Game()
    assert list(game.player.weapons) == [MagicBulletWeapon().name]


def test_weapon_menu_buy_and_select(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    menu = WeaponMenu(meta)
    menu.draw(pygame.display.get_surface())

    # Дефолтное оружие уже куплено и можно выбрать
    assert not menu.buttons[0].disabled
    menu._select(get_starter_weapon("magic_bullet"))
    assert menu.result is MagicBulletWeapon


def test_weapon_menu_buy_disabled_without_gold(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = WeaponMenu(meta)
    menu.draw(pygame.display.get_surface())

    # aura не куплена и золота не хватает
    assert not meta.is_weapon_owned("aura")
    assert menu.buttons[1].disabled
    menu._buy(get_starter_weapon("aura"))
    assert not meta.is_weapon_owned("aura")


def test_weapon_menu_buys_weapon(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    menu = WeaponMenu(meta)
    menu.draw(pygame.display.get_surface())

    menu._buy(get_starter_weapon("aura"))
    assert meta.is_weapon_owned("aura")
    assert meta.gold == 850
    # После покупки кнопка стала кнопкой выбора
    assert not menu.buttons[1].disabled
