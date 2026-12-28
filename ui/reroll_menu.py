import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import item_base_name, sorted_affixes
from settings import (
    ITEM_RARITIES,
    LEGENDARY_POWERS,
    REROLL_COST,
    SCREEN_WIDTH,
)
from ui.button_menu import ButtonMenu, ScrollablePool
from ui.tooltip import affix_line, draw_item_tooltip


# Ряды предметов пула: та же сетка, что в меню разбора
ROW_WIDTH = 260
FIRST_Y = 120
ROW_HEIGHT = 62
ROW_STEP = 66
BACK_Y = 506
MAX_ROWS = 5

# Кнопки «▲/▼» скролла пула: справа от рядов предметов
SCROLL_X = SCREEN_WIDTH // 2 + ROW_WIDTH // 2 + 6

# Ряд выбранного предмета: строка имени + кнопка реролла на каждый аффикс
AFFIX_FIRST_Y = 140
NAME_HEIGHT = 18
AFFIX_HEIGHT = 40
AFFIX_STEP = 44

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}


class RerollMenu(ScrollablePool, ButtonMenu):
    """Реролл аффиксов предметов пула за тряпки, как в Diablo III.

    Шаг 1 - выбор предмета из пула. Шаг 2 - выбор аффикса: первый
    реролл зачаровывает выбранный стат, прочие аффиксы запираются
    навсегда (показываются серыми с «запечатан»), зачарованный можно
    крутить дальше по цене редкости. Надетые предметы не рероллятся:
    сначала снимите их в инвентаре.
    """

    def __init__(self, meta_save):
        super().__init__("РЕРОЛЛ АФФИКСОВ")
        self.meta_save = meta_save
        self.tiny_font = pygame.font.Font(None, 14)
        self.selected_uid: int | None = None
        self.pool_offset = 0
        self._item_names: list[tuple[object, int]] = []
        self._pool_buttons: dict[int, Button] = {}
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._item_names = []
        self._pool_buttons = {}

        if self.selected_uid is None:
            self._build_pool()
        else:
            self._build_affixes()

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                BACK_Y,
                ROW_WIDTH,
                36,
                "Назад" if self.selected_uid is None else "К предметам",
                self.go_back if self.selected_uid is None else self._back_to_pool,
            )
        )

    def _build_pool(self):
        """Шаг 1: ряды предметов, клик выбирает предмет для реролла"""
        y = FIRST_Y
        for item in self._pool_window():
            if y + ROW_HEIGHT > BACK_Y:
                break
            self._item_names.append((item, y))
            button = self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                y,
                ROW_WIDTH,
                ROW_HEIGHT - 4,
                "",
                lambda picked=item.uid: self._select_item(picked),
                hint="выбрать аффикс",
            )
            self.buttons.append(button)
            self._pool_buttons[item.uid] = button
            y += ROW_STEP

        # Кнопки «▲/▼» скролла пула (только при переполнении окна)
        self.buttons.extend(self._pool_scroll_buttons(SCROLL_X, FIRST_Y, ROW_STEP))

    def _build_affixes(self):
        """Шаг 2: кнопки аффиксов выбранного предмета"""
        item = self._selected_item()
        if item is None:
            self.selected_uid = None
            self._build_pool()
            return
        self._item_names.append((item, AFFIX_FIRST_Y))
        material_id, count = REROLL_COST[item.rarity]
        material = ARMOR_MATERIALS[material_id]
        affixes = sorted_affixes(item)
        for index, affix in enumerate(affixes):
            locked = item.enchanted is not None and affix.stat_id != item.enchanted
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                    AFFIX_FIRST_Y + NAME_HEIGHT + index * AFFIX_STEP,
                    ROW_WIDTH,
                    AFFIX_HEIGHT,
                    self._affix_line(affix),
                    lambda picked=(item.uid, affix.stat_id): (
                        self._click_reroll(*picked)
                    ),
                    hint=(
                        "запечатан навсегда" if locked
                        else f"реролл -{count} {material.short_name}"
                    ),
                    disabled=locked,
                )
            )
        # Легендарное свойство рероллом не меняется - показываем запертым
        if item.legendary_power:
            power = LEGENDARY_POWERS[item.legendary_power]
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                    AFFIX_FIRST_Y + NAME_HEIGHT + len(affixes) * AFFIX_STEP,
                    ROW_WIDTH,
                    AFFIX_HEIGHT,
                    f"Легендарное свойство: {power.name}",
                    lambda: None,
                    hint="запечатано навсегда",
                    disabled=True,
                )
            )

    def _selected_item(self):
        return next(
            (
                item
                for item in self.meta_save.inventory
                if item.uid == self.selected_uid
            ),
            None,
        )

    def _select_item(self, uid: int):
        """Шаг 2: аффиксы выбранного предмета"""
        self.selected_uid = uid
        self._build_buttons()

    def _back_to_pool(self):
        """Вернуться к выбору предмета"""
        self.selected_uid = None
        self._build_buttons()

    def _materials_label(self) -> str:
        parts = [
            f"{material.name}: {self.meta_save.materials.get(material.id, 0)}"
            for material in ARMOR_MATERIALS.values()
        ]
        return " | ".join(parts)

    def pool_items(self) -> list:
        """Полный список предметов пула для скролла"""
        return self.meta_save.inventory

    def _pool_visible(self) -> bool:
        # На шаге выбора аффикса пула на экране нет - колесо не листает
        return self.selected_uid is None

    def handle_event(self, event):
        # Колесо мыши листает пул предметов
        if self.handle_pool_wheel(event):
            return
        super().handle_event(event)

    def _click_reroll(self, uid: int, stat_id: str):
        """Перероллить аффикс: тряпки списываются, стат выпадает заново"""
        if self.meta_save.reroll_affix(uid, stat_id):
            self.meta_save.save()
        self._build_buttons()

    def _affix_line(self, affix) -> str:
        """Строка аффикса: короткое имя стата, затем значение"""
        return affix_line(affix)

    def _draw_pool(self, screen):
        for item, y in self._item_names:
            rarity = RARITY_BY_ID[item.rarity]
            name = f"{item_base_name(item)} [{rarity.name}]"
            surface = self.tiny_font.render(name, True, rarity.color)
            screen.blit(
                surface,
                (SCREEN_WIDTH // 2 - surface.get_width() // 2, y + 4),
            )
            if item.legendary_power:
                power = LEGENDARY_POWERS[item.legendary_power]
                line = self.tiny_font.render(
                    power.name, True, rarity.color
                )
                screen.blit(
                    line,
                    (SCREEN_WIDTH // 2 - line.get_width() // 2, y + 18),
                )
        self._draw_pool_indicator(screen, SCROLL_X, FIRST_Y, ROW_STEP)

    def _hovered_item(self, mouse_pos):
        """Предмет пула под курсором для тултипа"""
        for uid, button in self._pool_buttons.items():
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
                    return item, "ЛКМ - выбрать аффикс"
        return None, None

    def _draw_tooltip(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        item, action = self._hovered_item(mouse_pos)
        if item is not None:
            draw_item_tooltip(screen, item, mouse_pos, self.tiny_font, action)

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_pool(screen)
        # Тултип последним слоем - поверх всего
        self._draw_tooltip(screen)
