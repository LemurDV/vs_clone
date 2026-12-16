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
    meta.equipment = {"barbarian": {"ring": 3, "boots": 1, "body": 2}}
    meta.save()

    loaded = MetaSave(path)
    slots = loaded.equipment["barbarian"]
    # Неизвестный слот вычищается, известные сохраняются
    assert slots == {"boots": 1, "body": 2}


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


def test_new_slot_stats_apply_to_run(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    base_crit_damage = player.critical_damage
    base_speed = player.speed

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {
        "barbarian": {"shoulders": 5, "bracers": 10, "boots": 15}
    }
    fake_game = SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],
    )
    apply_meta_upgrades(meta, fake_game)

    # Плечи 5 ур.: множитель размера 1 + 5 * 0.015 = 1.075
    assert abs(player.size_multiplier - 1.075) < 1e-9
    # Наручи 10 ур.: крит. урон +10 * 0.03 = +0.3
    assert abs(player.critical_damage - (base_crit_damage + 0.3)) < 1e-9
    # Обувь 15 ур.: скорость +15 * 0.02 = +0.3
    assert abs(player.speed - (base_speed + 0.3)) < 1e-9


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

    # Все слоты манекена реализованы и прокачиваются
    for slot_id in ("body", "gloves", "weapon", "shoulders", "bracers",
                    "helmet", "boots", "legs"):
        assert not menu._slot_buttons[slot_id].disabled

    # Прокат нагрудника первого героя (слот "тело" - buttons[6])
    menu._click_slot("body")
    assert meta.equipment_level("barbarian", "body") == 1
    assert meta.gold == 950
    assert meta.materials["scraps_rare"] == 9

    # Цена и прирост стата - внутри кубика слота
    assert menu._slot_lines("body") == [
        "Тело",
        "+2 HP",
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

    # Клик по слоту на максимальном уровне ничего не меняет
    meta.equipment = {"barbarian": {"legs": MAX_EQUIPMENT_LEVEL}}
    menu._build_buttons()
    menu._click_slot("legs")
    assert meta.equipment_level("barbarian", "legs") == MAX_EQUIPMENT_LEVEL


def test_equipment_menu_switches_character(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"wizard": {"weapon": 7}}
    menu = EquipmentMenu(meta)

    menu._select_character(CHARACTERS[1])
    assert menu.selected_character is CHARACTERS[1]
    menu.draw(pygame.display.get_surface())

    # У волшебника оружие 7 уровня - фиолетовый тир, прокат за эпик-куски
    assert meta.equipment_level("wizard", "weapon") == 7


def test_slot_border_colored_by_tier(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"barbarian": {"weapon": 5}}  # 5 = Синий тир
    menu = EquipmentMenu(meta)
    surface = pygame.display.get_surface()
    menu.draw(surface)

    rect = menu._slot_buttons["weapon"].rect
    # Рамка 2px: пиксель (x+1, y+1) лежит на рамке кубика
    assert surface.get_at((rect.x + 1, rect.y + 1))[:3] == (60, 140, 255)

    # 10-й уровень - фиолетовый тир, рамка перекрашивается
    meta.equipment = {"barbarian": {"weapon": 10}}
    menu._build_buttons()
    menu.draw(surface)
    assert surface.get_at((rect.x + 1, rect.y + 1))[:3] == (170, 0, 255)

    # 15-й уровень - оранжевый (максимальный) тир
    meta.equipment = {"barbarian": {"weapon": 15}}
    menu._build_buttons()
    menu.draw(surface)
    assert surface.get_at((rect.x + 1, rect.y + 1))[:3] == (255, 165, 0)


def test_equipment_icons_draw_for_implemented_slots():
    from entities.equipment_art import get_equipment_icon
    from meta.equipment import EQUIPMENT_SLOT_IDS

    for slot_id in EQUIPMENT_SLOT_IDS:
        icon = get_equipment_icon(slot_id, (60, 140, 255))
        opaque = any(
            icon.get_at((x, y))[3] > 0
            for x in range(0, icon.get_width(), 2)
            for y in range(0, icon.get_height(), 2)
        )
        assert opaque, slot_id


def test_new_slots_upgradable_in_menu(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)
    meta.bank_materials({"scraps_rare": 10})
    menu = EquipmentMenu(meta)

    # Плечи/наручи/шлем/обувь/поножи прокачиваются - все слоты реализованы
    assert not menu._slot_buttons["shoulders"].disabled
    assert not menu._slot_buttons["bracers"].disabled
    assert not menu._slot_buttons["boots"].disabled
    assert not menu._slot_buttons["helmet"].disabled
    assert not menu._slot_buttons["legs"].disabled

    menu._click_slot("shoulders")
    assert meta.equipment_level("barbarian", "shoulders") == 1
    # В кубике - текущий стат слота, а не прибавка за уровень
    assert menu._slot_lines("shoulders") == [
        "Плечи",
        "1.5% размер",
        "2 синих+100з",
    ]


def test_slot_lines_show_current_stat_value(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {
        "barbarian": {
            "gloves": 2,
            "helmet": 5,
            "legs": 10,
            "boots": 15,
        }
    }
    menu = EquipmentMenu(meta)

    # Проценты: ноль без знака, минус только у снижения
    assert menu._stat_value("gloves", 0) == "0% крит.шанс"
    assert menu._stat_value("gloves", 2) == "2% крит.шанс"
    assert menu._stat_value("shoulders", 1) == "1.5% размер"
    assert menu._stat_value("helmet", 5) == "-7.5% откат"
    # Единицы
    assert menu._stat_value("body", 3) == "+6 HP"
    assert menu._stat_value("boots", 15) == "+0.3 скорость"
    # Снаряды с русским склонением
    assert menu._stat_value("legs", 1) == "+0 снарядов"
    assert menu._stat_value("legs", 10) == "+2 снаряда"

    # Максимальный уровень: текущий стат + МАКС вместо цены
    meta.equipment = {"barbarian": {"legs": 15}}
    menu._build_buttons()
    assert menu._slot_lines("legs") == ["Поножи", "+3 снаряда", "МАКС"]


def test_helmet_cdr_applies_to_run(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"barbarian": {"helmet": 5}}
    fake_game = SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],
    )
    apply_meta_upgrades(meta, fake_game)

    # Шлем 5 ур.: кулдауны 1 - 5 * 0.015 = 0.925 от базовых
    assert abs(player.cooldown_multiplier - 0.925) < 1e-9


def test_cooldown_multiplier_speeds_up_weapons():
    from entities.enemies import SlimeEnemy
    from weapons.knife_weapon import KnifeWeapon

    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    weapon = KnifeWeapon()
    weapon.owner = player
    weapon.action_after_deal_damage()

    # Сразу после броска атаковать нельзя (куулдаун 600мс не прошёл)
    assert not weapon.can_attack()

    # Прошло 92.5% кулдауна - со шлемом (0.925) атака уже доступна,
    # без снижения - ещё нет
    elapsed = int(weapon.cooldown * 0.925) + 1
    weapon.last_attack_time -= elapsed
    player.cooldown_multiplier = 0.925
    assert weapon.can_attack()

    # Без шлема (множитель 1.0) тот же таймер - атаковать нельзя
    player.cooldown_multiplier = 1.0
    weapon.last_attack_time = pygame.time.get_ticks() - elapsed
    assert not weapon.can_attack()

    # Оружие без владельца - полный кулдаун
    weapon.owner = None
    weapon.last_attack_time = pygame.time.get_ticks() - elapsed
    assert not weapon.can_attack()


def test_legs_bonus_projectiles_apply_to_run(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.equipment = {"barbarian": {"legs": 10}}
    fake_game = SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],
    )
    apply_meta_upgrades(meta, fake_game)

    # Поножи 10 ур.: +1 снаряд за каждые 5 уровней = +2
    assert player.bonus_projectiles == 2


def test_legs_bonus_projectiles_add_knives_beyond_ceiling():
    from entities.enemies import SlimeEnemy
    from weapons.knife_weapon import KnifeWeapon

    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    player.bonus_projectiles = 4  # поножи 15-го уровня

    weapon = KnifeWeapon()
    weapon.owner = player
    enemies = [
        SlimeEnemy(200 + i * 40, 100) for i in range(6)
    ]

    weapon.throw_knives(enemies)

    # 1 базовый нож + 4 бонусных: потолок пассивки (4) бонусом пробивается
    assert len(weapon.projectiles) == 5


def test_legs_bonus_projectiles_add_laser_beams():
    from weapons.laser_beam_weapon import LaserBeamWeapon

    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    player.bonus_projectiles = 2

    laser = LaserBeamWeapon()
    laser.owner = player

    laser._create_beams(player.rect.center)

    assert len(laser.active_beams) == laser.beam_count + player.bonus_projectiles
