import pygame

from game import Game
from main import bank_run_results
from meta.characters import CHARACTERS
from meta.items import roll_item
from meta.save import MetaSave
from meta.weapons import get_starter_weapon
from ui.character_menu import CharacterMenu
from ui.start_menu import StartMenu
from weapons import (
    AxeWeapon,
    FrostAuraWeapon,
    KnifeWeapon,
    LaserBeamWeapon,
    MagicBulletWeapon,
    RailgunWeapon,
    ScytheWeapon,
)


def test_start_menu_builds_and_draws(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)

    # 6 персонажей + карусель сложности (3 кнопки)
    # + старт + 2 мелких действия (инвентарь, разбор)
    assert len(menu.buttons) == 12
    menu.draw(pygame.display.get_surface())


def test_auto_salvage_menu_buttons_fit_screen(tmp_path):
    """Кнопки редкостей не уезжают за правый край экрана.

    Регрессия: раскладка использовала сетку из двух действий
    стартового меню, при 4 кнопках последние уходили за экран.
    """
    from settings import SCREEN_WIDTH
    from ui.start_menu import AutoSalvageMenu

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = AutoSalvageMenu(meta)
    menu.draw(pygame.display.get_surface())

    assert len(menu.buttons) == 5  # 4 редкости + "Готово"
    for button in menu.buttons:
        assert button.rect.right <= SCREEN_WIDTH
        assert button.rect.x >= 0


def test_character_selection(tmp_path):
    menu = CharacterMenu()
    menu.draw(pygame.display.get_surface())
    menu._select(CHARACTERS[2])

    assert menu.result is CHARACTERS[2]


def test_start_menu_selection_flow(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)
    menu.draw(pygame.display.get_surface())

    # Дефолтный выбор: первый герой, лёгкая сложность
    assert menu.selected_character is CHARACTERS[0]
    assert menu.selected_difficulty == 1

    menu._select_character(CHARACTERS[3])
    menu._step_difficulty(1)
    menu._step_difficulty(1)
    menu._start_run()

    character, weapon_class, tier = menu.result
    assert character is CHARACTERS[3]
    assert weapon_class is ScytheWeapon
    assert tier == 3


def test_every_character_starts_with_own_weapon(tmp_path):
    expected = {
        "barbarian": AxeWeapon,
        "wizard": MagicBulletWeapon,
        "rogue": KnifeWeapon,
        "necromancer": ScytheWeapon,
        "cryomancer": FrostAuraWeapon,
        "artificer": RailgunWeapon,
    }
    for character in CHARACTERS:
        game = Game(character=character)
        weapon_class = expected[character.id]
        weapon_names = list(game.player.weapons)
        assert weapon_names == [weapon_class().name], character.id


def test_start_menu_has_four_difficulties(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = StartMenu(meta)

    menu._step_difficulty(1)
    menu._step_difficulty(1)
    menu._step_difficulty(1)
    menu._start_run()
    assert menu.result[2] == 4
    # После Кошмара идут уровни Кошмара, в конце карусель зацикливается
    menu._step_difficulty(1)
    assert menu.selected_difficulty == 5
    assert menu._difficulty_name() == "Кошмар 1"
    menu.selected_difficulty = 14
    menu._step_difficulty(1)
    assert menu.selected_difficulty == 1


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
    game = Game(
        character=CHARACTERS[2],
        weapon_class=get_starter_weapon("scythe").weapon_class,
        meta_save=meta,
    )

    assert "scythe" in game.player.weapons
    # Дерева больше нет: чистые базовые статы героя
    assert game.player.base_damage == 2.5
    assert game.player.max_health == 100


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


def test_run_defaults_to_character_weapon(tmp_path):
    # Без явного оружия забег стартует с оружием героя
    game = Game(character=CHARACTERS[1])  # волшебник -> пульки
    assert list(game.player.weapons) == [MagicBulletWeapon().name]
