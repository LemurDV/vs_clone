from entities.loot.equipment_drop import EquipmentDrop
from meta.characters import CHARACTERS
from meta.items import Item
from meta.save import MetaSave
from ui.inventory_menu import InventoryMenu
from ui.reroll_menu import RerollMenu
from ui.tooltip import tooltip_lines


def legendary_item(uid: int, slot_id: str, power_id: str) -> Item:
    return Item(
        uid=uid,
        slot_id=slot_id,
        rarity="orange",
        affixes=(),
        legendary_power=power_id,
    )


def test_inventory_cube_shows_legend_marker(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items([legendary_item(1, "weapon", "double_tick")])
    menu = InventoryMenu(meta)
    item = meta.inventory[0]
    lines, _rarity = menu._item_lines(item)
    # Ряд пула: имя + имя легендарного эффекта, статов в нём нет
    assert lines == ["Оружие [Оранжевый]", "Двойной тик"]

    assert meta.equip_item(CHARACTERS[0].id, 1)
    # Кубик слота - только имя слота, редкость видна по рамке
    slot_lines, _ = menu._slot_content("weapon")
    assert slot_lines == ["Оружие"]


def test_inventory_plain_item_cube(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items([Item(uid=2, slot_id="boots", rarity="blue", affixes=())])
    menu = InventoryMenu(meta)
    lines, _rarity = menu._item_lines(meta.inventory[0])
    assert lines == ["Обувь [Синий]"]


def test_inventory_limit_hint(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id
    meta.bank_items(
        [
            legendary_item(1, "weapon", "double_tick"),
            legendary_item(2, "body", "phoenix"),
            legendary_item(3, "helmet", "snowball"),
        ]
    )
    menu = InventoryMenu(meta)
    menu._click_item(1)
    menu._click_item(2)
    assert menu.hint is None
    # Третья легендарка - отказ и подсказка
    menu._click_item(3)
    assert menu.hint == "Максимум 2 легендарных свойства"
    assert meta.legendary_count(character_id) == 2


def test_inventory_limit_warning_in_tooltip(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id
    meta.bank_items(
        [
            legendary_item(1, "weapon", "double_tick"),
            legendary_item(2, "body", "phoenix"),
            legendary_item(3, "helmet", "snowball"),
        ]
    )
    menu = InventoryMenu(meta)
    menu._click_item(1)
    menu._click_item(2)
    # Третья легендарка в тултипе помечена предупреждением
    third = next(item for item in meta.inventory if item.uid == 3)
    assert menu._limit_warning(third)
    # А свап легендарки в её собственном слоте - нет
    first = meta.equipped_item(character_id, "weapon")
    assert menu._limit_warning(first) is None


def test_tooltip_lines_full_description(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items([legendary_item(1, "weapon", "double_tick")])
    menu = InventoryMenu(meta)

    tooltip = tooltip_lines(meta.inventory[0], "ЛКМ - надеть")
    texts = [text for text, _kind, _delta in tooltip]
    # Имя с легендаркой, редкость, полное описание, разбор, действие
    assert "Оружие [Двойной тик]" in texts
    assert "[Оранжевый]" in texts
    assert "Легендарное свойство: Двойной тик" in texts
    assert "Урон тиков яда, огня и кровотечения удваивается" in texts
    assert "Разбор: +2 Легендарные тряпки" in texts
    assert "ЛКМ - надеть" in texts


def test_reroll_shows_legendary_sealed(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items([legendary_item(7, "weapon", "double_tick")])
    menu = RerollMenu(meta)
    menu._select_item(7)
    # Шаг 2: кнопка легендарки заперта
    legendary_buttons = [
        button
        for button in menu.buttons
        if "Легендарное свойство" in button.label
    ]
    assert len(legendary_buttons) == 1
    assert legendary_buttons[0].disabled
    assert "запечатано" in legendary_buttons[0].hint


def test_drop_notification_contains_legendary_name():
    from game import Game

    game = Game()
    drop = EquipmentDrop(0, 0, legendary_item(1, "weapon", "double_tick"))
    drop.apply(game.player, game)
    notification = game.loot_notifications[-1]
    assert "Двойной тик" in notification.text
    assert "тики дотов x2" in notification.text
