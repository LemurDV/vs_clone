from game import Game
from meta.characters import CHARACTERS
from meta.items import Item
from meta.save import MetaSave
from ui.inventory_menu import InventoryMenu
from ui.reroll_menu import RerollMenu


def legendary_item(uid: int, slot_id: str, power_id: str) -> Item:
    return Item(
        uid=uid,
        slot_id=slot_id,
        rarity="orange",
        affixes=(),
        legendary_power=power_id,
    )


def test_inventory_shows_legendary_line(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items([legendary_item(1, "weapon", "double_tick")])
    menu = InventoryMenu(meta)
    item = meta.inventory[0]
    lines, _rarity = menu._item_lines(item)
    assert "★ Двойной тик" in lines

    # Надетый предмет - та же строка в кубике слота
    assert meta.equip_item(CHARACTERS[0].id, 1)
    slot_lines, _ = menu._slot_content("weapon")
    assert "★ Двойной тик" in slot_lines


def test_inventory_plain_item_has_no_legendary_line(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items(
        [Item(uid=2, slot_id="boots", rarity="blue", affixes=())]
    )
    menu = InventoryMenu(meta)
    lines, _rarity = menu._item_lines(meta.inventory[0])
    assert not any("★" in line for line in lines)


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


def test_reroll_shows_legendary_sealed(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_items([legendary_item(7, "weapon", "double_tick")])
    menu = RerollMenu(meta)
    menu._select_item(7)
    # Шаг 2: кнопка легендарки заперта
    legendary_buttons = [
        button
        for button in menu.buttons
        if "★" in button.label
    ]
    assert len(legendary_buttons) == 1
    assert legendary_buttons[0].disabled
    assert "запечатано" in legendary_buttons[0].hint


def test_drop_notification_contains_legendary_name():
    game = Game()
    from entities.loot.equipment_drop import EquipmentDrop

    drop = EquipmentDrop(0, 0, legendary_item(1, "weapon", "double_tick"))
    drop.apply(game.player, game)
    notification = game.loot_notifications[-1]
    assert "Двойной тик" in notification.text
