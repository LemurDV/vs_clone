import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import item_display_name, sorted_affixes
from settings import (
    AFFIX_STAT_NAMES,
    ITEM_RARITIES,
    SALVAGE_REWARDS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from settings.legendary_powers import LEGENDARY_POWERS


# Процентные статы аффиксов; откат оружия снижается - с минусом.
# Общий источник для тултипов и всех меню предметов
PERCENT_STATS = {
    "crit_chance",
    "crit_damage",
    "attack_size",
    "cooldown",
    "exp_gain",
    "coin_luck",
}

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}

# Отступы окна тултипа, шаг между строками и колонка дельт сравнения
PADDING_X = 8
PADDING_Y = 6
LINE_STEP = 2
CURSOR_OFFSET = 16
DELTA_GAP = 12

# Цвета строк тултипа по типу; редкость подставляется при отрисовке
_LINE_COLORS = {
    "name": (255, 255, 255),
    "rarity": None,  # цвет редкости предмета
    "affix": (190, 190, 190),
    "legend": None,  # цвет редкости предмета
    "legend_desc": (170, 170, 170),
    "salvage": (170, 170, 170),
    "action": (150, 150, 150),
    "warning": (255, 120, 120),
}
# Дельты сравнения: зелёный - улучшение, красный - ухудшение
DELTA_GOOD = (140, 230, 140)
DELTA_BAD = (255, 130, 130)


def affix_line(affix) -> str:
    """Строка аффикса: короткое имя стата, затем значение"""
    short = AFFIX_STAT_NAMES[affix.stat_id][1]
    if affix.stat_id not in PERCENT_STATS:
        return f"{short} +{affix.value:g}"
    if affix.stat_id == "cooldown":
        # Откат применяется отрицательно - показываем снижение
        return f"{short} -{affix.value * 100:g}%"
    return f"{short} +{affix.value * 100:g}%"


def affix_delta(affix, compare_item) -> tuple[str, bool] | None:
    """Дельта стата против надетого предмета: (текст, лучше ли) или None.

    У надетого стата нет - его значение считается нулём, дельта
    показывает полный вес нового стата. Равные значения не размечаются.
    У всех статов «больше = лучше»: откат оружия показывается как
    снижение, поэтому положительная дельта всегда улучшение.
    """
    compare_value = next(
        (
            other.value
            for other in compare_item.affixes
            if other.stat_id == affix.stat_id
        ),
        0,
    )
    delta = affix.value - compare_value
    if abs(delta) < 1e-9:
        return None
    if affix.stat_id in PERCENT_STATS:
        text = f"{delta * 100:+g}%"
    else:
        text = f"{delta:+g}"
    return (text, delta > 0)


def salvage_line(item) -> str:
    """Награда разбора предмета для тултипа (см. SALVAGE_REWARDS)"""
    material_id, count = SALVAGE_REWARDS[item.rarity]
    material = ARMOR_MATERIALS[material_id]
    return f"Разбор: +{count} {material.name}"


def tooltip_lines(item, action=None, warning=None, compare_item=None):
    """Строки тултипа предмета: (текст, тип, дельта).

    Дельта - (текст, лучше ли) против compare_item (надетый предмет
    того же слота) или None, когда сравнивать не с чем/равно. Типы:
    name, rarity, affix, legend, legend_desc, salvage, action, warning.
    """
    rarity = RARITY_BY_ID[item.rarity]
    lines = [(item_display_name(item), "name", None)]
    lines.append((f"[{rarity.name}]", "rarity", None))
    lines.extend(
        (
            affix_line(affix),
            "affix",
            affix_delta(affix, compare_item)
            if compare_item is not None
            else None,
        )
        for affix in sorted_affixes(item)
    )
    if item.legendary_power:
        power = LEGENDARY_POWERS[item.legendary_power]
        lines.append((f"Легендарное свойство: {power.name}", "legend", None))
        lines.append((power.description, "legend_desc", None))
    lines.append((salvage_line(item), "salvage", None))
    if compare_item is not None and compare_item.legendary_power and not item.legendary_power:
        replaced = LEGENDARY_POWERS[compare_item.legendary_power].name
        lines.append((f"Заменит легендарное свойство: {replaced}", "warning", None))
    if action:
        lines.append((action, "action", None))
    if warning:
        lines.append((warning, "warning", None))
    return lines


def tooltip_position(width, height, mouse_pos) -> tuple[int, int]:
    """Позиция окна тултипа у курсора с клампом к краям экрана.

    У правого края окно раскрывается влево от курсора, у нижнего -
    поднимается выше.
    """
    x = mouse_pos[0] + CURSOR_OFFSET
    y = mouse_pos[1] + CURSOR_OFFSET
    if x + width > SCREEN_WIDTH:
        x = mouse_pos[0] - width - CURSOR_OFFSET
    if y + height > SCREEN_HEIGHT:
        y = SCREEN_HEIGHT - height - 4
    return max(0, x), max(0, y)


def draw_item_tooltip(
    screen, item, mouse_pos, font, action=None, warning=None, compare_item=None
):
    """Плавающее окно с описанием предмета возле курсора, как в D3.

    Размер окна подстраивается под текст, позиция клампится к краям
    экрана: у правого края окно раскрывается влево от курсора. Дельты
    сравнения рисуются правой колонкой (зелёный - улучшение).
    """
    lines = tooltip_lines(item, action, warning, compare_item)
    if not lines:
        return
    rarity = RARITY_BY_ID[item.rarity]
    surfaces = [
        font.render(text, True, _LINE_COLORS[_kind] or rarity.color)
        for text, _kind, _delta in lines
    ]
    # Дельты сравнения - правая колонка, выравнивание по правому краю
    delta_surfaces = [
        font.render(delta[0], True, DELTA_GOOD if delta[1] else DELTA_BAD)
        if delta is not None
        else None
        for _text, _kind, delta in lines
    ]
    delta_widths = [s.get_width() for s in delta_surfaces if s]
    gap = DELTA_GAP if delta_widths else 0
    width = (
        max(surface.get_width() for surface in surfaces)
        + gap
        + (max(delta_widths) if delta_widths else 0)
        + PADDING_X * 2
    )
    height = (
        sum(surface.get_height() for surface in surfaces)
        + (len(surfaces) - 1) * LINE_STEP
        + PADDING_Y * 2
    )

    panel = pygame.Surface((width, height), pygame.SRCALPHA)
    panel.fill((10, 10, 10, 230))
    pygame.draw.rect(panel, (*rarity.color, 255), panel.get_rect(), 2)

    line_y = PADDING_Y
    for surface, delta_surface in zip(surfaces, delta_surfaces):
        panel.blit(surface, (PADDING_X, line_y))
        if delta_surface is not None:
            panel.blit(
                delta_surface,
                (width - PADDING_X - delta_surface.get_width(), line_y),
            )
        line_y += surface.get_height() + LINE_STEP

    x, y = tooltip_position(width, height, mouse_pos)
    screen.blit(panel, (x, y))
