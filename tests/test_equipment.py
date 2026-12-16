from types import SimpleNamespace

import pygame

from entities.player import Player
from meta.characters import CHARACTERS
from meta.equipment import (
    MAX_EQUIPMENT_LEVEL,
    tier_for_level,
    upgrade_cost,
)
from meta.save import MetaSave
from meta.tree import apply_meta_upgrades
from systems.evolution_manager import WeaponEvolutionManager
from systems.loot_system import LootSystem
from ui.equipment_menu import EquipmentMenu
from ui.improvements_menu import ImprovementsMenu


def test_upgrade_cost_curve():
    # Внутри тира: 1, 2, 3, 4, 5 кусков и золото той же кривой
    assert upgrade_cost(0) == ("scraps_rare", 1, 50)
    assert upgrade_cost(3) == ("scraps_rare", 4, 200)
    assert upgrade_cost(4) == ("scraps_rare", 5, 250)
    # Стыки тиров: материал меняется на качество выше
    assert upgrade_cost(5) == ("scraps_epic", 1, 50)
    assert upgrade_cost(9) == ("scraps_epic", 5, 250)
    assert upgrade_cost(10) == ("scraps_legendary", 1, 50)
    assert upgrade_cost(14) == ("scraps_legendary", 5, 250)


def test_tier_for_level():
    assert tier_for_level(0).name == "Белый"
    assert tier_for_level(4).name == "Белый"
    assert tier_for_level(5).name == "Синий"
    assert tier_for_level(9).name == "Синий"
    assert tier_for_level(10).name == "Фиолетовый"
    assert tier_for_level(14).name == "Фиолетовый"
    assert tier_for_level(MAX_EQUIPMENT_LEVEL).name == "Оранжевый"


def test_upgrade_equipment_deducts_resources(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(1000)
    meta.bank_materials({"scraps_rare": 15})

    assert meta.upgrade_equipment("barbarian", "body")
    assert meta.equipment_level("barbarian", "body") == 1
    assert meta.gold == 950
    assert meta.materials["scraps_rare"] == 14

    meta.save()
    loaded = MetaSave(path)
    assert loaded.equipment_level("barbarian", "body") == 1


def test_upgrade_equipment_needs_gold_and_materials(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))

    # Есть куски, нет золота
    meta.bank_materials({"scraps_rare": 10})
    assert not meta.upgrade_equipment("rogue", "gloves")

    # Есть золото, нет кусков
    meta.gold = 1000
    meta.materials = {}
    assert not meta.upgrade_equipment("rogue", "gloves")
    assert meta.equipment_level("rogue", "gloves") == 0


def test_upgrade_equipment_capped_at_max(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(100_000)
    meta.bank_materials({"scraps_rare": 50, "scraps_epic": 50,
                         "scraps_legendary": 50})
    meta.equipment = {"barbarian": {"weapon": MAX_EQUIPMENT_LEVEL}}

    assert not meta.upgrade_equipment("barbarian", "weapon")
    assert meta.gold == 100_000


def test_equipment_is_per_character(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    meta.bank_materials({"scraps_rare": 5})

    assert meta.upgrade_equipment("barbarian", "body")
    assert meta.equipment_level("barbarian", "body") == 1
    assert meta.equipment_level("wizard", "body") == 0


def test_equipment_load_filters_unknown_slots(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.equipment = {"barbarian": {"helmet": 3, "boots": 1, "body": 2}}
    meta.save()

    loaded = MetaSave(path)
    slots = loaded.equipment["barbarian"]
    assert slots == {"body": 2}


def test_equipment_stats_apply_to_run(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    base_hp = player.max_health
    base_damage = player.base_damage
    base_crit = player.critical_chance

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"barbarian": {"body": 3, "gloves": 2, "weapon": 4}}
    fake_game = SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],
    )
    apply_meta_upgrades(meta, fake_game)

    assert player.max_health == base_hp + 6
    assert player.health == base_hp + 6
    assert abs(player.critical_chance - (base_crit + 0.02)) < 1e-9
    assert player.base_damage == base_damage + 4


def test_equipment_stats_only_for_owning_character(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    base_hp = player.max_health

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"wizard": {"body": 5}}
    fake_game = SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],  # варвар
    )
    apply_meta_upgrades(meta, fake_game)

    assert player.max_health == base_hp


def test_improvements_menu_builds_and_draws(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    menu = ImprovementsMenu(meta)

    assert len(menu.buttons) == 3
    menu.draw(pygame.display.get_surface())


def test_equipment_menu_builds_draws_and_upgrades(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    meta.bank_materials({"scraps_rare": 10})
    menu = EquipmentMenu(meta)
    menu.draw(pygame.display.get_surface())

    # 3 героя + 8 слотов манекена + сокет самоцвета + "Назад"
    assert len(menu.buttons) == 13

    # Нереализованные слоты серые с подписью "в разработке"
    helmet = menu.buttons[3]
    assert helmet.disabled
    assert menu._slot_lines("helmet") == ["Шлем", "в разработке"]

    # Прокат нагрудника первого героя (слот "тело" - buttons[6])
    menu._click_slot("body")
    assert meta.equipment_level("barbarian", "body") == 1
    assert meta.gold == 950
    assert meta.materials["scraps_rare"] == 9

    # Цена и прирост стата - внутри кубика слота
    assert menu._slot_lines("body") == [
        "Тело",
        "ур.1 +2/ур.",
        "2 синих+100з",
    ]

    # После траты золота слот блокируется для прокачки
    meta.gold = 0
    menu._build_buttons()
    assert menu.buttons[6].disabled

    menu.draw(pygame.display.get_surface())


def test_equipment_menu_click_slot_upgrades_and_selects(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    meta.bank_materials({"scraps_rare": 10})
    menu = EquipmentMenu(meta)

    menu._click_slot("weapon")
    assert menu.selected_slot == "weapon"
    assert meta.equipment_level("barbarian", "weapon") == 1
    assert meta.gold == 950

    # Клик по заблокированному слоту ничего не меняет
    menu._click_slot("helmet")
    assert meta.equipment_level("barbarian", "helmet") == 0


def test_equipment_menu_switches_character(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"wizard": {"weapon": 7}}
    menu = EquipmentMenu(meta)

    menu._select_character(CHARACTERS[1])
    assert menu.selected_character is CHARACTERS[1]
    menu.draw(pygame.display.get_surface())

    # У волшебника оружие 7 уровня - фиолетовый тир, прокат за эпик-куски
    assert meta.equipment_level("wizard", "weapon") == 7
