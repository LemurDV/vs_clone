import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import item_display_name, sorted_affixes
from settings import (
    AFFIX_STAT_NAMES,
    ITEM_RARITIES,
    SALVAGE_REWARDS,
    SCREEN_WIDTH,
)
from ui.button import Button
from ui.button_menu import ButtonMenu


# Ряды предметов пула: тот же правый столбец, что в инвентаре
ROW_WIDTH = 260
ROW_HEIGHT = 72
ROW_STEP = 76
FIRST_Y = 120
MAX_ROWS = 5

# Процентные статы аффиксов; откат оружия снижается - с минусом
PERCENT_STATS = {"crit_chance", "crit_damage", "attack_size", "cooldown", "exp_gain", "coin_luck"}

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}

# Подпись редкости во множественном числе для кнопок массового разбора
PLURAL_RARITY_NAMES = {
    "white": "белые",
    "blue": "синие",
    "purple": "фиолетовые",
    "orange": "оранжевые",
}

# Кнопки «Разобрать все…» правым столбцом против рядов пула
BULK_WIDTH = 240
BULK_HEIGHT = 36
BULK_STEP = 42


class SalvageMenu(ButtonMenu):
    """Разбор предметов пула на тряпки.

    Клик по предмету разбирает его сразу: на кнопке ряда вынесена
    награда (например «Разобрать (+2 синих)»). Надетые предметы здесь
    не видны - сначала снимите их в инвентаре.
    """

    def __init__(self, meta_save):
        super().__init__("РАЗБОР ПРЕДМЕТОВ")
        self.meta_save = meta_save
        self.tiny_font = pygame.font.Font(None, 14)
        self._row_buttons: dict[int, Button] = {}
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._row_buttons = {}

        for row, item in enumerate(self.meta_save.inventory[:MAX_ROWS]):
            material_id, count = SALVAGE_REWARDS[item.rarity]
            material = ARMOR_MATERIALS[material_id]
            button = self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                FIRST_Y + row * ROW_STEP,
                ROW_WIDTH,
                ROW_HEIGHT,
                f"Разобрать (+{count} {material.short_name})",
                lambda picked=item.uid: self._click_salvage(picked),
            )
            self.buttons.append(button)
            self._row_buttons[item.uid] = button

        # Столбец массового разбора: одна кнопка на редкость пула
        pool_rarities = {item.rarity for item in self.meta_save.inventory}
        for index, rarity in enumerate(ITEM_RARITIES):
            count = sum(
                1
                for item in self.meta_save.inventory
                if item.rarity == rarity.id
            )
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 + ROW_WIDTH // 2 + 10,
                    FIRST_Y + index * BULK_STEP,
                    BULK_WIDTH,
                    BULK_HEIGHT,
                    f"Разобрать все {PLURAL_RARITY_NAMES[rarity.id]}"
                    f" ({count})",
                    lambda picked=rarity.id: self._salvage_all(picked),
                    disabled=rarity.id not in pool_rarities,
                )
            )

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                FIRST_Y + MAX_ROWS * ROW_STEP + 6,
                ROW_WIDTH,
                36,
                "Назад",
                self.go_back,
            )
        )

    def _materials_label(self) -> str:
        parts = [
            f"{material.name}: {self.meta_save.materials.get(material.id, 0)}"
            for material in ARMOR_MATERIALS.values()
        ]
        return " | ".join(parts)

    def _click_salvage(self, uid: int):
        """Разобрать предмет: тряпки начисляются, предмет исчезает"""
        if self.meta_save.salvage_item(uid):
            self.meta_save.save()
        self._build_buttons()

    def _salvage_all(self, rarity_id: str):
        """Разобрать все предметы редкости из пула за один клик"""
        salvaged = False
        for item in list(self.meta_save.inventory):
            if item.rarity == rarity_id and self.meta_save.salvage_item(item.uid):
                salvaged = True
        if salvaged:
            self.meta_save.save()
        self._build_buttons()

    def _affix_line(self, affix) -> str:
        """Строка аффикса: короткое имя стата, затем значение"""
        short = AFFIX_STAT_NAMES[affix.stat_id][1]
        if affix.stat_id not in PERCENT_STATS:
            return f"{short} +{affix.value:g}"
        if affix.stat_id == "cooldown":
            # Откат применяется отрицательно - показываем снижение
            return f"{short} -{affix.value * 100:g}%"
        return f"{short} +{affix.value * 100:g}%"

    def _item_lines(self, item) -> list[str]:
        """Строки ряда: имя предмета с редкостью и его аффиксы"""
        rarity = RARITY_BY_ID[item.rarity]
        lines = [f"{item_display_name(item)} [{rarity.name}]"]
        lines.extend(self._affix_line(affix) for affix in sorted_affixes(item))
        return lines

    def _draw_pool(self, screen):
        for item in self.meta_save.inventory[:MAX_ROWS]:
            rect = self._row_buttons[item.uid].rect
            rarity = RARITY_BY_ID[item.rarity]
            line_y = rect.y + 3
            for line in self._item_lines(item):
                surface = self.tiny_font.render(line, True, rarity.color)
                screen.blit(surface, (rect.x + 6, line_y))
                line_y += surface.get_height() + 1

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_pool(screen)
