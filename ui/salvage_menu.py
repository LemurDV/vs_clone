import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import item_base_name
from settings import (
    ITEM_RARITIES,
    LEGENDARY_POWERS,
    SALVAGE_REWARDS,
    SCREEN_WIDTH,
)
from ui.button import Button
from ui.button_menu import ButtonMenu, ScrollablePool
from ui.synthesis_menu import MaterialSynthesisMenu
from ui.tooltip import draw_item_tooltip


# Ряды предметов пула: тот же правый столбец, что в инвентаре
ROW_WIDTH = 260
ROW_HEIGHT = 72
ROW_STEP = 76
FIRST_Y = 120
MAX_ROWS = 5

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}

# Кнопки «▲/▼» скролла пула: слева от рядов предметов
SCROLL_X = SCREEN_WIDTH // 2 - ROW_WIDTH // 2 - 34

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


class SalvageMenu(ScrollablePool, ButtonMenu):
    """Разбор предметов пула на тряпки.

    Клик по предмету разбирает его сразу: на кнопке ряда вынесена
    награда (например «Разобрать (+2 синих)»). Надетые предметы здесь
    не видны - сначала снимите их в инвентаре. Пул листается колесом
    мыши и кнопками «▲/▼».
    """

    def __init__(self, meta_save):
        super().__init__("РАЗБОР ПРЕДМЕТОВ")
        self.meta_save = meta_save
        self.tiny_font = pygame.font.Font(None, 14)
        self.pool_offset = 0
        self._row_buttons: dict[int, Button] = {}
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._row_buttons = {}

        for row, item in enumerate(self._pool_window()):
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

        # Кнопки «▲/▼» скролла пула (только при переполнении окна)
        self.buttons.extend(
            self._pool_scroll_buttons(SCROLL_X, FIRST_Y, ROW_STEP)
        )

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
                    # Мелкий шрифт: длинные подписи не влезают в 26-й
                    small=True,
                )
            )

        # Вход в синтез тряпок: правый столбец под «Разобрать все…»
        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 + ROW_WIDTH // 2 + 10,
                FIRST_Y + len(ITEM_RARITIES) * BULK_STEP + 6,
                BULK_WIDTH,
                BULK_HEIGHT,
                "Синтез тряпок",
                self._open_synthesis,
                small=True,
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

    def pool_items(self) -> list:
        """Полный список предметов пула для скролла"""
        return self.meta_save.inventory

    def handle_event(self, event):
        # Колесо мыши листает пул предметов
        if self.handle_pool_wheel(event):
            return
        super().handle_event(event)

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

    def _open_synthesis(self):
        """Открыть синтез тряпок; после выхода - перестроиться"""
        if not MaterialSynthesisMenu(self.meta_save).run():
            # Крест окна в подменю - закрываем приложение
            self.app_running = False
            self.active = False
            return
        self._build_buttons()

    def run(self) -> bool:
        """False, если приложение закрывают крестом окна в подменю"""
        self.app_running = True
        super().run()
        return self.app_running

    def _item_lines(self, item) -> list[str]:
        """Строки ряда: имя предмета с редкостью и имя легендарного эффекта"""
        rarity = RARITY_BY_ID[item.rarity]
        lines = [f"{item_base_name(item)} [{rarity.name}]"]
        if item.legendary_power:
            lines.append(LEGENDARY_POWERS[item.legendary_power].name)
        return lines

    def _hovered_item(self, mouse_pos):
        """Предмет пула под курсором для тултипа"""
        for uid, button in self._row_buttons.items():
            if button.rect.collidepoint(mouse_pos):
                item = next(
                    (
                        item
                        for item in self.meta_save.inventory
                        if item.uid == uid
                    ),
                    None,
                )
                if item is not None:
                    return item, "ЛКМ - разобрать"
        return None, None

    def _draw_tooltip(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        item, action = self._hovered_item(mouse_pos)
        if item is not None:
            draw_item_tooltip(screen, item, mouse_pos, self.tiny_font, action)

    def _draw_pool(self, screen):
        for item in self._pool_window():
            rect = self._row_buttons[item.uid].rect
            rarity = RARITY_BY_ID[item.rarity]
            line_y = rect.y + 3
            for line in self._item_lines(item):
                surface = self.tiny_font.render(line, True, rarity.color)
                screen.blit(surface, (rect.x + 6, line_y))
                line_y += surface.get_height() + 1
        self._draw_pool_indicator(screen, SCROLL_X, FIRST_Y, ROW_STEP)

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_pool(screen)
        # Тултип последним слоем - поверх всего
        self._draw_tooltip(screen)
