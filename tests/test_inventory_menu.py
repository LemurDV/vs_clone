import pygame

from meta.characters import CHARACTERS
from meta.equipment import ARMOR_MATERIALS
from meta.items import ItemAffix, roll_item, roll_single_affix
from meta.save import MetaSave
from settings import REROLL_COST, SALVAGE_REWARDS
from ui.inventory_menu import InventoryMenu
from ui.reroll_menu import RerollMenu
from ui.salvage_menu import SalvageMenu


def make_meta(tmp_path):
    return MetaSave(str(tmp_path / "meta_save.json"))


def test_inventory_menu_bonus_lines_without_equipment(tmp_path):
    menu = InventoryMenu(make_meta(tmp_path))
    assert menu._bonus_lines() == ["Нет бонусов"]


def test_inventory_menu_bonus_lines_sum_equipment_affixes(tmp_path):
    import dataclasses

    meta = make_meta(tmp_path)
    first = roll_item("gloves", "white")
    second = roll_item("body", "white")
    first = dataclasses.replace(
        first,
        affixes=(ItemAffix("base_damage", 2), ItemAffix("crit_chance", 0.03)),
    )
    second = dataclasses.replace(
        second,
        affixes=(ItemAffix("base_damage", 3), ItemAffix("crit_chance", 0.02)),
    )
    meta.bank_items([first, second])
    menu = InventoryMenu(meta)
    menu._click_item(first.uid)
    menu._click_item(second.uid)

    # Одинаковые статы нескольких предметов суммируются
    lines = menu._bonus_lines()
    assert "урон +5" in lines
    assert "К.Ш +5%" in lines

    # Переключение героя: у него экипировки нет, у варвара всё на месте
    menu._select_character(CHARACTERS[1])
    assert menu._bonus_lines() == ["Нет бонусов"]
    menu._select_character(CHARACTERS[0])
    assert "урон +5" in menu._bonus_lines()


def test_inventory_menu_builds_and_draws_empty(tmp_path):
    meta = make_meta(tmp_path)
    menu = InventoryMenu(meta)

    # 4 героя + 8 слотов манекена + сокет + "Реролл" + "Разбор" + "Назад"
    assert len(menu.buttons) == 18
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

    # Клик по предмету пула сразу надевает его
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


def test_inventory_menu_buttons_do_not_overlap(tmp_path):
    import random

    meta = make_meta(tmp_path)
    meta.gems["fire"] = 2
    meta.gems["water"] = 1
    random.seed(3)
    meta.bank_items([roll_item("weapon", "blue", uid=1)])

    def assert_no_overlap(menu):
        rects = [button.rect for button in menu.buttons]
        for index, rect in enumerate(rects):
            for other in rects[index + 1:]:
                assert not rect.colliderect(other), (rect, other)

    # Пустой сокет, вставленный камень и выбор камня - во всех состояниях
    # кнопки не перекрываются (перекрытие = клик уходит в кнопку под ней)
    assert_no_overlap(InventoryMenu(meta))

    meta.equip_item("barbarian", 1)
    meta.socket_gem("barbarian", "fire")
    menu = InventoryMenu(meta)
    assert_no_overlap(menu)

    # Смена камня: камень снимается и открывается ряд выбора
    meta.unsocket_gem("barbarian")
    menu.choosing_gem = True
    menu._build_buttons()
    assert_no_overlap(menu)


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


def test_inventory_menu_pool_scrolls_when_overflowing(tmp_path):
    meta = make_meta(tmp_path)
    items = [roll_item("gloves", "white", uid=i) for i in range(1, 8)]
    meta.bank_items(items)
    menu = InventoryMenu(meta)

    # Окно показывает первые 5, кнопки скролла на месте
    assert [item.uid for item in menu._pool_window()] == [1, 2, 3, 4, 5]
    labels = [button.label for button in menu.buttons]
    assert "▲" in labels and "▼" in labels
    assert menu._pool_indicator() == "1-5 из 7"

    # Кнопка «▼» листает окно вперёд
    down = next(b for b in menu.buttons if b.label == "▼")
    down.on_click()
    assert menu.pool_offset == 1
    assert [item.uid for item in menu._pool_window()] == [2, 3, 4, 5, 6]

    # Кламп снизу: окно не выезжает за конец списка
    down.on_click()
    assert menu.pool_offset == 2
    assert [item.uid for item in menu._pool_window()] == [3, 4, 5, 6, 7]
    down.on_click()
    assert menu.pool_offset == 2

    # Кнопка «▲» и кламп сверху
    up = next(b for b in menu.buttons if b.label == "▲")
    up.on_click()
    assert menu.pool_offset == 1
    up.on_click()
    up.on_click()
    assert menu.pool_offset == 0


def test_inventory_menu_pool_wheel_scrolls(tmp_path):
    meta = make_meta(tmp_path)
    items = [roll_item("gloves", "white", uid=i) for i in range(1, 8)]
    meta.bank_items(items)
    menu = InventoryMenu(meta)

    # Колесо вниз листает вперёд, колесо вверх - назад (с клампом)
    menu.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
    assert menu.pool_offset == 1
    menu.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=1))
    assert menu.pool_offset == 0
    menu.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=1))
    assert menu.pool_offset == 0


def test_inventory_menu_small_pool_has_no_scroll(tmp_path):
    meta = make_meta(tmp_path)
    meta.bank_items([roll_item("gloves", "white", uid=1)])
    menu = InventoryMenu(meta)

    labels = [button.label for button in menu.buttons]
    assert "▲" not in labels and "▼" not in labels
    assert menu._pool_indicator() is None
    # Колесо на неполном пуле ничего не ломает
    menu.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
    assert menu.pool_offset == 0


def test_inventory_menu_pool_offset_clamps_after_equip(tmp_path):
    meta = make_meta(tmp_path)
    items = [roll_item("gloves", "white", uid=i) for i in range(1, 8)]
    meta.bank_items(items)
    menu = InventoryMenu(meta)
    menu.pool_offset = 2

    # Надели последний предмет: окно сжалось, смещение откатилось
    menu._click_item(7)
    assert menu.pool_offset == 1
    assert [item.uid for item in menu._pool_window()] == [2, 3, 4, 5, 6]


def test_reroll_menu_pool_scrolls_when_overflowing(tmp_path):
    meta = make_meta(tmp_path)
    items = [roll_item("gloves", "white", uid=i) for i in range(1, 8)]
    meta.bank_items(items)
    menu = RerollMenu(meta)

    assert [item.uid for item in menu._pool_window()] == [1, 2, 3, 4, 5]
    labels = [button.label for button in menu.buttons]
    assert "▲" in labels and "▼" in labels

    down = next(b for b in menu.buttons if b.label == "▼")
    down.on_click()
    assert [item.uid for item in menu._pool_window()] == [2, 3, 4, 5, 6]

    # На шаге аффиксов колёсико пул не листает (пула на экране нет)
    menu._select_item(1)
    offset_before = menu.pool_offset
    menu.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
    assert menu.pool_offset == offset_before


def test_salvage_menu_pool_scrolls_when_overflowing(tmp_path):
    meta = make_meta(tmp_path)
    items = [roll_item("gloves", "white", uid=i) for i in range(1, 8)]
    meta.bank_items(items)
    menu = SalvageMenu(meta)

    assert [item.uid for item in menu._pool_window()] == [1, 2, 3, 4, 5]
    labels = [button.label for button in menu.buttons]
    assert "▲" in labels and "▼" in labels

    down = next(b for b in menu.buttons if b.label == "▼")
    down.on_click()
    assert [item.uid for item in menu._pool_window()] == [2, 3, 4, 5, 6]
    assert menu._pool_indicator() == "2-6 из 7"


def test_scrollable_menus_buttons_do_not_overlap(tmp_path):
    """Кнопки «▲/▼» не перекрывают ряды пула и прочие кнопки меню"""
    meta = make_meta(tmp_path)
    meta.bank_items(
        [roll_item("gloves", "white", uid=i) for i in range(1, 8)]
    )

    for menu in (InventoryMenu(meta), SalvageMenu(meta), RerollMenu(meta)):
        rects = [button.rect for button in menu.buttons]
        for index, rect in enumerate(rects):
            for other in rects[index + 1:]:
                assert not rect.colliderect(other), (rect, other)


def test_inventory_menu_has_salvage_button(tmp_path):
    meta = make_meta(tmp_path)
    menu = InventoryMenu(meta)

    labels = [button.label for button in menu.buttons]
    assert "Разбор" in labels
    assert "Реролл" in labels


def test_reroll_menu_builds_and_draws_empty(tmp_path):
    meta = make_meta(tmp_path)
    menu = RerollMenu(meta)

    # Пустой пул: только "Назад"
    assert len(menu.buttons) == 1
    menu.draw(pygame.display.get_surface())


def test_reroll_menu_click_rerolls_single_affix(tmp_path):
    import random

    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue", uid=1)
    meta.bank_items([item])
    meta.materials["scraps_rare"] = 10
    menu = RerollMenu(meta)

    # Шаг 1 - выбор предмета, шаг 2 - реролл аффикса: засеянный
    # контрольный ролл даёт ровно тот же новый аффикс, что и клик
    menu._select_item(1)
    stat_id = item.affixes[0].stat_id
    frozen = item.affixes[1]
    random.seed(123)
    menu._click_reroll(1, stat_id)
    random.seed(123)
    expected = roll_single_affix("gloves", "blue", (frozen.stat_id,))
    material_id, count = REROLL_COST[item.rarity]
    assert meta.inventory[0].uid == 1
    assert meta.inventory[0].affixes[1] == frozen
    assert meta.inventory[0].affixes[0] == expected
    assert meta.inventory[0].enchanted == meta.inventory[0].affixes[0].stat_id
    assert meta.materials[material_id] == 10 - count

    menu.draw(pygame.display.get_surface())


def test_reroll_menu_affix_button_shows_cost(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue")
    meta.bank_items([item])
    menu = RerollMenu(meta)
    menu._select_item(item.uid)

    material_id, count = REROLL_COST[item.rarity]
    assert len(menu.buttons) == 3  # по кнопке на аффикс + "К предметам"
    for button in menu.buttons[:2]:
        assert button.hint == f"реролл -{count} {ARMOR_MATERIALS[material_id].short_name}"


def test_reroll_menu_locked_affixes_disabled_after_reroll(tmp_path):
    import random

    from meta.items import sorted_affixes

    meta = make_meta(tmp_path)
    item = roll_item("gloves", "purple", uid=1)
    meta.bank_items([item])
    meta.materials["scraps_epic"] = 100
    menu = RerollMenu(meta)

    # До реролла все аффиксы активны
    menu._select_item(1)
    assert all(not button.disabled for button in menu.buttons[:3])

    # После реролла выбранного аффикса прочие заперты: серые «запечатан»
    stat_id = item.affixes[0].stat_id
    random.seed(1)
    menu._click_reroll(1, stat_id)
    # Зачарован слот: ищем его по итоговому зачарованному стату
    enchanted_stat = meta.inventory[0].enchanted
    enchanted_index = [
        affix.stat_id for affix in sorted_affixes(meta.inventory[0])
    ].index(enchanted_stat)
    hints = [button.hint for button in menu.buttons[:3]]
    disabled = [button.disabled for button in menu.buttons[:3]]
    assert hints[enchanted_index] == (
        f"реролл -4 {ARMOR_MATERIALS['scraps_epic'].short_name}"
    )
    assert not disabled[enchanted_index]
    for index, (hint, is_disabled) in enumerate(zip(hints, disabled)):
        if index != enchanted_index:
            assert hint == "запечатан навсегда"
            assert is_disabled

    # Возврат к выбору предмета и повторный вход: блокировка на месте
    menu._back_to_pool()
    menu._select_item(1)
    for index, button in enumerate(menu.buttons[:3]):
        assert button.disabled == (index != enchanted_index)


def test_reroll_menu_back_button_returns_to_pool(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue", uid=1)
    meta.bank_items([item])
    menu = RerollMenu(meta)

    menu._select_item(1)
    assert menu.selected_uid == 1
    back = menu.buttons[-1]
    assert back.label == "К предметам"
    back.on_click()
    assert menu.selected_uid is None
    assert menu.buttons[-1].label == "Назад"


def test_reroll_menu_affix_buttons_do_not_overlap(tmp_path):
    meta = make_meta(tmp_path)
    # Оранжевое оружие: 4 аффикса - у каждого своя кнопка в ряду
    item = roll_item("weapon", "orange", uid=1)
    meta.bank_items([item])
    menu = RerollMenu(meta)
    menu._select_item(1)

    rects = [button.rect for button in menu.buttons if button.hint]
    assert len(rects) == 4
    assert len(set((r.x, r.y) for r in rects)) == 4
    assert sorted(r.y for r in rects) == [r.y for r in rects]


def test_reroll_menu_click_without_materials_is_noop(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue", uid=1)
    meta.bank_items([item])
    menu = RerollMenu(meta)

    # Тряпок нет: клик ничего не меняет
    menu._click_reroll(1, item.affixes[0].stat_id)
    assert meta.inventory[0] == item
    assert meta.materials == {}


def test_salvage_menu_builds_and_draws_empty(tmp_path):
    meta = make_meta(tmp_path)
    menu = SalvageMenu(meta)

    # Пустой пул: "Назад", 4 неактивные кнопки "Разобрать все..."
    # и "Синтез тряпок"
    assert len(menu.buttons) == 6
    menu.draw(pygame.display.get_surface())


def test_salvage_menu_click_salvages_item(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue")
    meta.bank_items([item])
    menu = SalvageMenu(meta)

    # Клик по ряду предмета сразу разбирает его
    menu._click_salvage(item.uid)
    material_id, count = SALVAGE_REWARDS[item.rarity]
    assert meta.inventory == []
    assert meta.materials[material_id] == count
    assert item.uid not in menu._row_buttons

    menu.draw(pygame.display.get_surface())


def test_salvage_menu_row_label_shows_reward(tmp_path):
    meta = make_meta(tmp_path)
    blue = roll_item("gloves", "blue")
    white = roll_item("body", "white")
    meta.bank_items([blue, white])
    menu = SalvageMenu(meta)

    blue_material, blue_count = SALVAGE_REWARDS[blue.rarity]
    expected_blue = (
        f"Разобрать (+{blue_count} "
        f"{ARMOR_MATERIALS[blue_material].short_name})"
    )
    labels = [button.label for button in menu.buttons]
    assert expected_blue in labels

    # Белый предмет разбирается на белые тряпки
    white_material, white_count = SALVAGE_REWARDS[white.rarity]
    assert white_material == "scraps_common"
    assert white_count == 1


def test_salvage_menu_back_button_and_rebuild(tmp_path):
    meta = make_meta(tmp_path)
    item = roll_item("gloves", "blue")
    meta.bank_items([item])
    menu = SalvageMenu(meta)
    menu._click_salvage(item.uid)

    # После разбора кнопка ряда исчезла, "Назад" и "Синтез тряпок" остались
    assert len(menu.buttons) == 6
    assert "Назад" in [button.label for button in menu.buttons]


def test_salvage_menu_salvage_all_by_rarity(tmp_path):
    meta = make_meta(tmp_path)
    white = roll_item("gloves", "white")
    second_white = roll_item("body", "white")
    blue = roll_item("gloves", "blue")
    meta.bank_items([white, second_white, blue])
    menu = SalvageMenu(meta)

    # Кнопка «Разобрать все белые» убирает только белые предметы
    menu._salvage_all("white")
    assert meta.inventory == [blue]
    white_material, white_count = SALVAGE_REWARDS["white"]
    assert meta.materials[white_material] == white_count * 2
    assert menu._row_buttons.keys() == {blue.uid}

    # Разбор несуществующей редкости пустого пула ничего не меняет
    menu._salvage_all("orange")
    assert meta.inventory == [blue]

    menu.draw(pygame.display.get_surface())
