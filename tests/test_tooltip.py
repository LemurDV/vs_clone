import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import Item, ItemAffix, roll_item
from settings import SCREEN_HEIGHT, SCREEN_WIDTH
from settings.legendary_powers import LEGENDARY_POWERS
from ui.tooltip import (
    affix_delta,
    affix_line,
    draw_item_tooltip,
    salvage_line,
    tooltip_lines,
    tooltip_position,
)


def legendary_item(uid: int, slot_id: str, power_id: str) -> Item:
    return Item(
        uid=uid,
        slot_id=slot_id,
        rarity="orange",
        affixes=(),
        legendary_power=power_id,
    )


def texts(lines):
    return [text for text, _kind, _delta in lines]


def test_tooltip_lines_structure():
    item = Item(
        uid=1,
        slot_id="gloves",
        rarity="orange",
        affixes=(ItemAffix("crit_chance", 0.12),),
        legendary_power="glass_cannon",
    )
    lines = tooltip_lines(
        item, "ЛКМ - надеть", "Максимум 2 легендарных свойства"
    )
    kinds = [kind for _text, kind, _delta in lines]
    assert kinds == [
        "name",
        "rarity",
        "affix",
        "legend",
        "legend_desc",
        "salvage",
        "action",
        "warning",
    ]
    assert "Перчатки [Стеклянная пушка]" in texts(lines)
    assert "К.Ш +12%" in texts(lines)
    assert "Легендарное свойство: Стеклянная пушка" in texts(lines)
    # Полное описание легендарки, не микро-вариант
    assert LEGENDARY_POWERS["glass_cannon"].description in texts(lines)
    assert "Максимум 2 легендарных свойства" in texts(lines)


def test_affix_line_formats():
    assert affix_line(ItemAffix("base_damage", 3)) == "урон +3"
    assert affix_line(ItemAffix("crit_chance", 0.12)) == "К.Ш +12%"
    assert affix_line(ItemAffix("cooldown", 0.1)) == "откат -10%"


def test_affix_delta_basic():
    equipped = Item(
        uid=1,
        slot_id="gloves",
        rarity="blue",
        affixes=(ItemAffix("crit_chance", 0.10), ItemAffix("base_damage", 2)),
    )
    candidate = Item(
        uid=2,
        slot_id="gloves",
        rarity="orange",
        affixes=(ItemAffix("crit_chance", 0.12),),
    )
    # Улучшение: +2%
    assert affix_delta(candidate.affixes[0], equipped) == ("+2%", True)
    # Стат есть у надетого, но нет у кандидата - дельту не показываем
    # (строки кандидата строятся только из его аффиксов)


def test_affix_delta_downgrade_and_new_stat():
    equipped = Item(
        uid=1,
        slot_id="gloves",
        rarity="orange",
        affixes=(ItemAffix("crit_chance", 0.14), ItemAffix("base_damage", 5)),
    )
    candidate = Item(
        uid=2,
        slot_id="gloves",
        rarity="purple",
        affixes=(ItemAffix("crit_chance", 0.07), ItemAffix("vampire", 1)),
    )
    # Ухудшение: -7%
    delta = affix_delta(candidate.affixes[0], equipped)
    assert delta == ("-7%", False)
    # Нового стата у надетого нет - дельта равна полному значению
    assert affix_delta(candidate.affixes[1], equipped) == ("+1", True)


def test_affix_delta_equal_values_not_marked():
    equipped = Item(
        uid=1,
        slot_id="gloves",
        rarity="orange",
        affixes=(ItemAffix("vampire", 2),),
    )
    candidate = Item(
        uid=2,
        slot_id="gloves",
        rarity="orange",
        affixes=(ItemAffix("vampire", 2),),
    )
    assert affix_delta(candidate.affixes[0], equipped) is None


def test_tooltip_comparison_lines():
    equipped = Item(
        uid=1,
        slot_id="weapon",
        rarity="orange",
        affixes=(ItemAffix("base_damage", 6),),
        legendary_power="double_tick",
    )
    candidate = Item(
        uid=2,
        slot_id="weapon",
        rarity="purple",
        affixes=(ItemAffix("base_damage", 5),),
    )
    lines = tooltip_lines(candidate, compare_item=equipped)
    # Дельта урона: -1 (ухудшение)
    affix_entries = [line for line in lines if line[1] == "affix"]
    assert affix_entries[0] == ("урон +5", "affix", ("-1", False))
    # Наведённый без легендарки, надетый с ней - предупреждение о замене
    assert "Заменит легендарное свойство: Двойной тик" in texts(lines)


def test_tooltip_no_replacement_note_when_both_legendary():
    equipped = Item(
        uid=1,
        slot_id="weapon",
        rarity="orange",
        affixes=(),
        legendary_power="double_tick",
    )
    candidate = Item(
        uid=2,
        slot_id="weapon",
        rarity="orange",
        affixes=(),
        legendary_power="giant_hunter",
    )
    lines = tooltip_lines(candidate, compare_item=equipped)
    assert not any("Заменит" in text for text in texts(lines))


def test_salvage_line():
    item = roll_item("boots", "white")
    assert salvage_line(item) == "Разбор: +1 Белые тряпки"


def test_tooltip_position_clamps_to_screen():
    width, height = 120, 200
    # Свободная зона: окно справа-снизу от курсора
    assert tooltip_position(width, height, (100, 100)) == (116, 116)
    # Правый край: окно раскрывается влево от курсора
    x, y = tooltip_position(width, height, (SCREEN_WIDTH - 20, 100))
    assert x + width <= SCREEN_WIDTH
    assert x < SCREEN_WIDTH - 20
    # Нижний край: окно поднимается выше
    x, y = tooltip_position(width, height, (100, SCREEN_HEIGHT - 10))
    assert y + height <= SCREEN_HEIGHT
    # Левый верхний угол: окно со сдвигом от курсора, без минуса
    assert tooltip_position(width, height, (0, 0)) == (16, 16)


def test_draw_item_tooltip_smoke():
    screen = pygame.display.get_surface()
    item = legendary_item(1, "weapon", "double_tick")
    font = pygame.font.Font(None, 14)
    draw_item_tooltip(screen, item, (100, 100), font, "ЛКМ - надеть")
    draw_item_tooltip(
        screen,
        item,
        (SCREEN_WIDTH, SCREEN_HEIGHT),
        font,
        warning="предупреждение",
    )
    # Сравнение с дельтами тоже отрисовывается
    equipped = Item(
        uid=2,
        slot_id="weapon",
        rarity="orange",
        affixes=(ItemAffix("base_damage", 6),),
        legendary_power="double_tick",
    )
    candidate = Item(
        uid=3,
        slot_id="weapon",
        rarity="purple",
        affixes=(ItemAffix("base_damage", 5), ItemAffix("crit_chance", 0.08)),
    )
    draw_item_tooltip(screen, candidate, (100, 100), font, compare_item=equipped)
