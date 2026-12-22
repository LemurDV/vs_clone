import pygame

from meta.characters import CHARACTERS
from meta.items import roll_item
from meta.save import MetaSave
from ui.inventory_menu import InventoryMenu


def make_meta(tmp_path):
    return MetaSave(str(tmp_path / "meta_save.json"))


def test_inventory_menu_builds_and_draws_empty(tmp_path):
    meta = make_meta(tmp_path)
    menu = InventoryMenu(meta)

    # 4 героя + 8 слотов манекена + сокет самоцвета + "Назад"
    assert len(menu.buttons) == 14
    menu.draw(pygame.display.get_surface())

    # Пустые слоты показывают "Пусто" и заблокированы
    lines, rarity = menu._slot_content("gloves")
    assert lines == ["Перчатки", "Пусто"]
    assert rarity is None
    assert menu._slot_buttons["gloves"].disabled


def test_inventory_menu_equip_from_pool(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue")
    meta.bank_items([item])
    menu = InventoryMenu(meta)

    # Клик по предмету пула надевает его на выбранного героя
    menu._click_item(item.uid)
    assert meta.equipped_item("barbarian", "gloves") is item
    assert meta.inventory == []
    assert item.uid not in menu._pool_buttons
    assert not menu._slot_buttons["gloves"].disabled

    menu.draw(pygame.display.get_surface())


def test_inventory_menu_swap_returns_previous_to_pool(tmp_path):
    meta = make_meta(tmp_path)
    first = roll_item("gloves", "blue")
    second = roll_item("gloves", "purple")
    meta.bank_items([first, second])
    menu = InventoryMenu(meta)

    menu._click_item(first.uid)
    assert meta.equipped_item("barbarian", "gloves") is first

    # Второй предмет того же слота: надевается, первый уходит в пул
    menu._click_item(second.uid)
    assert meta.equipped_item("barbarian", "gloves") is second
    assert meta.inventory == [first]
    assert first.uid in menu._pool_buttons


def test_inventory_menu_unequip_returns_item_to_pool(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue")
    meta.bank_items([item])
    menu = InventoryMenu(meta)
    menu._click_item(item.uid)

    # Клик по занятому слоту снимает предмет в пул
    menu._click_slot("gloves")
    assert meta.equipped_item("barbarian", "gloves") is None
    assert meta.inventory == [item]
    assert item.uid in menu._pool_buttons
    assert menu._slot_buttons["gloves"].disabled


def test_inventory_menu_switch_keeps_per_character_equipped(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue")
    meta.bank_items([item])
    menu = InventoryMenu(meta)
    menu._click_item(item.uid)

    # Переключение на волшебника: его слоты пусты, надетое варвара цело
    menu._select_character(CHARACTERS[1])
    menu.draw(pygame.display.get_surface())
    assert menu._slot_content("gloves") == (["Перчатки", "Пусто"], None)
    assert meta.equipped_item("barbarian", "gloves") is item

    # Возврат к варвару: надетый предмет снова в кубике слота
    menu._select_character(CHARACTERS[0])
    lines, rarity = menu._slot_content("gloves")
    assert lines[0] == "Перчатки"
    assert rarity is not None


def test_inventory_menu_unequip_click_on_empty_slot_is_noop(tmp_path):
    meta = make_meta(tmp_path)
    menu = InventoryMenu(meta)

    # Пустой слот не вызывает снятие и не меняет пул
    menu._click_slot("gloves")
    assert meta.equipped_item("barbarian", "gloves") is None
    assert meta.inventory == []
