from unittest.mock import patch

import pygame

from elements import BloodElement, FireElement, ToxicElement
from entities.enemies import SlimeEnemy
from game import Game
from meta.characters import CHARACTERS
from meta.save import MetaSave
from settings import GEM_FIRE, GEM_TOXIC
from systems.effect_manager import EffectType
from ui.inventory_menu import InventoryMenu
from weapons import AxeWeapon, ScytheWeapon


BARBARIAN = next(c for c in CHARACTERS if c.id == "barbarian")


def make_meta(tmp_path, gold: int = 1000, gems: int = 10):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(gold)
    meta.gems[GEM_FIRE] = gems
    return meta

def test_socket_gem_consumes_gem_and_persists(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = make_meta(tmp_path)

    assert meta.socket_gem("barbarian", GEM_FIRE)
    assert meta.gems[GEM_FIRE] == 9
    assert meta.socketed_gem("barbarian") == (GEM_FIRE, 1)
    assert meta.gem_level("barbarian") == 1

    meta.save()
    loaded = MetaSave(path)
    assert loaded.socketed_gem("barbarian") == (GEM_FIRE, 1)


def test_socket_gem_needs_gem_and_free_slot(tmp_path):
    meta = make_meta(tmp_path, gems=0)

    # Нет камней
    assert not meta.socket_gem("barbarian", GEM_FIRE)
    assert meta.socketed_gem("barbarian") is None

    # Слот уже занят
    meta.gems[GEM_FIRE] = 1
    assert meta.socket_gem("barbarian", GEM_FIRE)
    assert not meta.socket_gem("barbarian", GEM_FIRE)

    # Неизвестный самоцвет
    meta2 = make_meta(tmp_path, gems=5)
    assert not meta2.socket_gem("wizard", "not_a_gem")


def test_upgrade_gem_uses_gems_and_gold(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = make_meta(tmp_path)
    meta.socket_gem("barbarian", GEM_FIRE)
    meta.gold = 500

    # 1 -> 2: 1 камень + 100 золота
    assert meta.can_upgrade_gem("barbarian")
    assert meta.upgrade_gem("barbarian")
    assert meta.gem_level("barbarian") == 2
    assert meta.gems[GEM_FIRE] == 8
    assert meta.gold == 400

    meta.save()
    assert MetaSave(path).gem_level("barbarian") == 2


def test_upgrade_gem_needs_resources_and_capped_at_max(tmp_path):
    meta = make_meta(tmp_path, gold=0, gems=1)
    meta.socket_gem("barbarian", GEM_FIRE)

    # Нет золота
    assert not meta.can_upgrade_gem("barbarian")
    assert not meta.upgrade_gem("barbarian")

    # 1 -> 2: нужен ещё 1 камень (сокет потратил свой) + 100 золота
    meta.gold = 10_000
    meta.gems[GEM_FIRE] = 1
    assert meta.upgrade_gem("barbarian")
    assert meta.gem_level("barbarian") == 2

    # 2 -> 3: нужно 2 камня, не осталось
    assert not meta.upgrade_gem("barbarian")

    # 2 -> 5: 2 + 3 + 4 = 9 камней
    meta.gems[GEM_FIRE] = 9
    for _ in range(3):
        assert meta.upgrade_gem("barbarian")
    assert meta.gem_level("barbarian") == 5

    # Максимальный уровень
    assert not meta.can_upgrade_gem("barbarian")
    assert not meta.upgrade_gem("barbarian")


def test_socket_load_filters_unknown_and_invalid(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.sockets = {
        "barbarian": {GEM_FIRE: 3},
        "wizard": {"not_a_gem": 2},
        "rogue": {GEM_FIRE: 99},
    }
    meta.save()

    loaded = MetaSave(path)
    assert loaded.socketed_gem("barbarian") == (GEM_FIRE, 3)
    assert loaded.socketed_gem("wizard") is None
    assert loaded.socketed_gem("rogue") is None


def test_socketed_gem_applies_to_run(tmp_path):
    meta = make_meta(tmp_path)
    meta.socket_gem("barbarian", GEM_FIRE)
    meta.upgrade_gem("barbarian")  # уровень 2 -> шанс 20%

    game = Game(character=BARBARIAN, meta_save=meta)

    fires = [e for e in game.player.elements if isinstance(e, FireElement)]
    assert len(fires) == 1
    assert fires[0].level == 2
    assert abs(fires[0].burn_chance - 0.2) < 1e-9


def test_run_without_socket_has_no_elements(tmp_path):
    meta = make_meta(tmp_path)
    game = Game(meta_save=meta)

    assert game.player.elements == []


def test_socketed_fire_enables_evolution(tmp_path):
    meta = make_meta(tmp_path)
    meta.socket_gem("barbarian", GEM_FIRE)
    game = Game(character=BARBARIAN, meta_save=meta)
    game.player.add_weapon(ScytheWeapon())

    # Сокетный огонь учитывается эволюциями: огонь один - коса не эволюирует
    assert "scythe" in game.player.weapons

    game.player.add_element(BloodElement())
    assert "blood_scythe" in game.player.weapons
    assert "scythe" not in game.player.weapons


def test_socketed_toxic_applies_to_run(tmp_path):
    meta = make_meta(tmp_path, gems=0)
    meta.gems[GEM_TOXIC] = 5
    meta.socket_gem("barbarian", GEM_TOXIC)

    game = Game(character=BARBARIAN, meta_save=meta)

    toxics = [e for e in game.player.elements if isinstance(e, ToxicElement)]
    assert len(toxics) == 1
    assert toxics[0].level == 1
    assert abs(toxics[0].poison_chance - 0.15) < 1e-9


def test_socket_opens_gem_choice_for_multiple_types(tmp_path):
    meta = make_meta(tmp_path, gems=2)
    meta.gems[GEM_TOXIC] = 1
    menu = InventoryMenu(meta)

    # Несколько типов камней - первый клик открывает выбор, не вставляет
    menu._click_socket()
    assert menu.choosing_gem
    assert meta.socketed_gem("barbarian") is None

    # В ряду выбора только типы камней в наличии, с их количеством
    labels = [button.label for button in menu.buttons]
    assert "Огонь x2" in labels
    assert "Яд x1" in labels

    # Выбор камня вставляет именно его
    menu._pick_gem(GEM_TOXIC)
    assert meta.socketed_gem("barbarian") == (GEM_TOXIC, 1)
    assert meta.gems[GEM_TOXIC] == 0
    assert not menu.choosing_gem


def test_socket_choice_cancels_on_second_socket_click(tmp_path):
    meta = make_meta(tmp_path, gems=2)
    meta.gems[GEM_TOXIC] = 1
    menu = InventoryMenu(meta)

    menu._click_socket()  # открыли выбор
    menu._click_socket()  # повторный клик по сокету - отмена

    assert not menu.choosing_gem
    assert meta.socketed_gem("barbarian") is None
    assert meta.gems[GEM_FIRE] == 2  # камни не потрачены


def test_unsocket_returns_invested_gems(tmp_path):
    meta = make_meta(tmp_path)
    meta.socket_gem("barbarian", GEM_FIRE)  # -1 камень, уровень 1
    meta.gold = 10_000
    meta.gems[GEM_FIRE] = 6
    meta.upgrade_gem("barbarian")  # 1 -> 2: -1 (осталось 5)
    meta.upgrade_gem("barbarian")  # 2 -> 3: -2 (осталось 3)

    # Вложено: 1 за вставку + 1 + 2 за прокачки = 4 камня
    assert meta.unsocket_gem("barbarian")
    assert meta.socketed_gem("barbarian") is None
    assert meta.gems[GEM_FIRE] == 3 + 4

    # Повторное снятие невозможно
    assert not meta.unsocket_gem("barbarian")


def test_unsocketed_run_has_no_element(tmp_path):
    meta = make_meta(tmp_path)
    meta.socket_gem("barbarian", GEM_FIRE)
    meta.unsocket_gem("barbarian")

    game = Game(character=BARBARIAN, meta_save=meta)
    assert game.player.elements == []


def test_replace_button_swaps_socketed_gem(tmp_path):
    meta = make_meta(tmp_path, gems=2)
    meta.gems[GEM_TOXIC] = 1
    meta.socket_gem("barbarian", GEM_FIRE)
    menu = InventoryMenu(meta)

    # У вставленного камня есть кнопка смены
    labels = [button.label for button in menu.buttons]
    assert "Сменить" in labels

    # Смена: камень снят с возвратом, открыт выбор нового
    menu._click_replace()
    assert meta.socketed_gem("barbarian") is None
    assert menu.choosing_gem
    assert meta.gems[GEM_FIRE] == 2  # 2 - 1 за вставку + 1 возврат

    menu._pick_gem(GEM_TOXIC)
    assert meta.socketed_gem("barbarian") == (GEM_TOXIC, 1)
    assert not menu.choosing_gem


def test_replace_persists_after_save(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.gems[GEM_TOXIC] = 1
    meta.socket_gem("barbarian", GEM_FIRE)
    meta.unsocket_gem("barbarian")
    meta.socket_gem("barbarian", GEM_TOXIC)
    meta.save()

    loaded = MetaSave(path)
    assert loaded.socketed_gem("barbarian") == (GEM_TOXIC, 1)


def test_socket_click_sockets_then_upgrades(tmp_path):
    meta = make_meta(tmp_path, gems=3)
    menu = InventoryMenu(meta)
    menu.draw(pygame.display.get_surface())

    # 4 героя + 8 слотов + сокет + "Реролл" + "Разбор" + "Назад"
    assert len(menu.buttons) == 16

    menu._click_socket()
    assert meta.socketed_gem("barbarian") == (GEM_FIRE, 1)
    assert meta.gems[GEM_FIRE] == 2

    menu._click_socket()
    assert meta.gem_level("barbarian") == 2
    assert meta.gems[GEM_FIRE] == 1
    assert meta.gold == 1000 - 100  # 1 -> 2 стоит 1 камень + 100 золота


def test_socket_button_disabled_without_gems(tmp_path):
    meta = make_meta(tmp_path, gems=0)
    menu = InventoryMenu(meta)
    menu.draw(pygame.display.get_surface())

    assert menu._socket_button.disabled

    # Вставленный самоцвет без ресурсов тоже заблокирован
    meta.gems[GEM_FIRE] = 1
    meta.socket_gem("barbarian", GEM_FIRE)  # камень уходит в сокет
    menu._build_buttons()
    assert menu._socket_button.disabled
    assert menu._socket_lines("barbarian") == ["Огонь ур.1", "1 камней+100з"]


def test_socket_lines_max_level(tmp_path):
    meta = make_meta(tmp_path)
    meta.sockets = {"barbarian": {GEM_FIRE: 5}}
    menu = InventoryMenu(meta)

    assert menu._socket_lines("barbarian") == ["Огонь ур.5", "МАКС"]
    assert menu._socket_button.disabled


def test_gem_burn_applies_from_socketed_run(tmp_path):
    meta = make_meta(tmp_path)
    meta.socket_gem("barbarian", GEM_FIRE)
    game = Game(character=BARBARIAN, meta_save=meta)

    enemy = SlimeEnemy(400, 300)
    enemy.health = enemy.max_health = 1_000_000
    axe = AxeWeapon()
    game.player.add_weapon(axe)

    with patch("random.random", return_value=0.0):
        game.collision_system.deal_damage_to_enemies([enemy], axe)

    assert EffectType.BURN in enemy.active_effects
