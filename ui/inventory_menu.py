import pygame

from assets.cache import get_image
from meta.characters import CHARACTERS
from meta.equipment import ARMOR_MATERIALS, EQUIPMENT_SLOTS
from meta.items import item_display_name, sorted_affixes
from settings import (
    AFFIX_STAT_NAMES,
    FIRE_MAX_LEVEL,
    GEM_IDS,
    GEM_SPRITES,
    GEM_UI_NAMES,
    ITEM_RARITIES,
    LEGENDARY_POWERS,
    MAX_LEGENDARY_POWERS,
    SCREEN_WIDTH,
    STAT_ORDER,
    gem_upgrade_cost,
)
from ui.button import Button
from ui.button_menu import ButtonMenu
from ui.reroll_menu import RerollMenu
from ui.salvage_menu import SalvageMenu


# Раскладка слотов-манекена как в экипировке: три ровные колонны,
# у каждого слота свой размер как на манекене
SLOT_LAYOUT = [
    ("shoulders", 205, 186, 96, 64),
    ("helmet", 352, 186, 96, 72),
    ("bracers", 499, 268, 96, 64),
    ("body", 352, 266, 96, 100),
    ("gloves", 205, 268, 96, 64),
    ("weapon", 205, 374, 96, 110),
    ("legs", 352, 374, 96, 84),
    ("boots", 352, 466, 96, 84),
]

ALL_SLOTS = {slot.id: slot for slot in EQUIPMENT_SLOTS}

# Кубик сокета самоцвета - под слотом оружия
SOCKET_RECT = (205, 496, 96, 56)

# Ряд выбора камня и кнопка «Сменить»: под сокетом, чтобы не перекрывать
# слот оружия - клик в зоне перекрытия уходил в оружие под кнопкой
GEM_CHOICE_CELL_WIDTH = 104
GEM_CHOICE_CELL_HEIGHT = 40
GEM_CHOICE_Y = SOCKET_RECT[1] + SOCKET_RECT[3] + 2

# Процентные статы аффиксов; откат оружия снижается - с минусом
PERCENT_STATS = {"crit_chance", "crit_damage", "attack_size", "cooldown", "exp_gain", "coin_luck"}

# Пул инвентаря справа от манекена: ряды предметов (ниже ячеек героев,
# чтобы клики по верхнему ряду не переключали героя)
POOL_X = 620
POOL_ROW_WIDTH = 168
POOL_ROW_HEIGHT = 70
POOL_ROW_STEP = 73
POOL_FIRST_Y = 182
POOL_MAX_ROWS = 5

# Панель суммарных бонусов экипировки слева от манекена
BONUS_X = 10
BONUS_Y = 190
BONUS_WIDTH = 185
BONUS_LINE_STEP = 2

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}


class InventoryMenu(ButtonMenu):
    """Инвентарь героя: манекен с надетыми предметами и общий пул.

    Каждый слот манекена показывает надетый предмет с аффиксами
    в цвете редкости - редкость видна сразу. Клик по занятому слоту
    снимает предмет в пул, клик по предмету пула надевает его
    в свой слот (прежний предмет слота возвращается в пул).
    Реролл аффиксов и разбор на тряпки - в отдельных меню
    (кнопки «Реролл» и «Разбор» под пулом).
    """

    def __init__(self, meta_save):
        super().__init__("ИНВЕНТАРЬ")
        self.meta_save = meta_save
        self.selected_character = CHARACTERS[0]
        self.app_running = True
        # Выбор типа камня для пустого сокета (несколько типов камней)
        self.choosing_gem = False
        # Подсказка отказа надевания (лимит легендарок)
        self.hint: str | None = None
        # Шрифты кубиков: имя покрупнее, служебные строки мелкие
        self.slot_font = pygame.font.Font(None, 22)
        self.tiny_font = pygame.font.Font(None, 14)
        self._slot_buttons: dict[str, Button] = {}
        self._pool_buttons: dict[int, Button] = {}
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._slot_buttons = {}
        self._pool_buttons = {}
        self.hint = None

        # Ряд выбора героя: 6 узких ячеек, чтобы герои влезли в экран
        hero_cell_width, hero_cell_gap = 115, 8
        grid_x = SCREEN_WIDTH // 2 - (
            len(CHARACTERS) * hero_cell_width
            + (len(CHARACTERS) - 1) * hero_cell_gap
        ) // 2
        for index, character in enumerate(CHARACTERS):
            self.buttons.append(
                self.make_button(
                    grid_x + index * (hero_cell_width + hero_cell_gap),
                    140,
                    hero_cell_width,
                    40,
                    character.name,
                    lambda selected=character: self._select_character(selected),
                    selected=self.selected_character is character,
                )
            )

        # Кубики слотов манекена: клик по занятому слоту снимает предмет
        for slot_id, x, y, width, height in SLOT_LAYOUT:
            equipped = self.meta_save.equipped_item(
                self.selected_character.id, slot_id
            )
            button = self.make_button(
                x,
                y,
                width,
                height,
                "",
                lambda picked=slot_id: self._click_slot(picked),
                disabled=equipped is None,
            )
            self.buttons.append(button)
            self._slot_buttons[slot_id] = button

        # Кубик сокета самоцвета (под оружием): вставка или прокачка
        self._socket_button = self.make_button(
            *SOCKET_RECT,
            "",
            self._click_socket,
            disabled=self._socket_disabled(),
        )
        self.buttons.append(self._socket_button)

        # Кнопка смены вставленного камня: снять с возвратом и выбрать новый
        if self.meta_save.socketed_gem(self.selected_character.id):
            self._replace_button = self.make_button(
                SOCKET_RECT[0],
                GEM_CHOICE_Y,
                SOCKET_RECT[2],
                GEM_CHOICE_CELL_HEIGHT,
                "Сменить",
                self._click_replace,
            )
            self.buttons.append(self._replace_button)

        # Ряд выбора камня: типы камней в наличии, клик вставляет выбранный
        if self.choosing_gem:
            for index, gem_id in enumerate(sorted(self._owned_gem_ids())):
                self.buttons.append(
                    self.make_button(
                        SOCKET_RECT[0] + index * GEM_CHOICE_CELL_WIDTH,
                        GEM_CHOICE_Y,
                        GEM_CHOICE_CELL_WIDTH - 8,
                        GEM_CHOICE_CELL_HEIGHT,
                        f"{GEM_UI_NAMES[gem_id]} "
                        f"x{self.meta_save.gems[gem_id]}",
                        lambda picked=gem_id: self._pick_gem(picked),
                    )
                )

        # Ряды пула инвентаря: клик по предмету надевает его на героя
        for row, item in enumerate(self.meta_save.inventory[:POOL_MAX_ROWS]):
            button = self.make_button(
                POOL_X,
                POOL_FIRST_Y + row * POOL_ROW_STEP,
                POOL_ROW_WIDTH,
                POOL_ROW_HEIGHT,
                "",
                lambda picked=item.uid: self._click_item(picked),
            )
            self.buttons.append(button)
            self._pool_buttons[item.uid] = button

        # Кнопки реролла, разбора и выхода: три части в ряд под пулом
        third_width = (POOL_ROW_WIDTH - 16) // 3
        bottom_y = POOL_FIRST_Y + POOL_MAX_ROWS * POOL_ROW_STEP + 6
        for index, (label, on_click) in enumerate(
            [
                ("Реролл", self._open_reroll),
                ("Разбор", self._open_salvage),
                ("Назад", self.go_back),
            ]
        ):
            self.buttons.append(
                self.make_button(
                    POOL_X + index * (third_width + 8),
                    bottom_y,
                    third_width,
                    36,
                    label,
                    on_click,
                    small=True,
                )
            )

    def _owned_gem_ids(self) -> list[str]:
        """Типы камней в наличии, по возрастанию имени"""
        return [
            gem_id
            for gem_id in sorted(GEM_IDS)
            if self.meta_save.gems.get(gem_id, 0) > 0
        ]

    def _materials_label(self) -> str:
        parts = [
            f"{material.short_name.capitalize()}: "
            f"{self.meta_save.materials.get(material.id, 0)}"
            for material in ARMOR_MATERIALS.values()
        ]
        total_gems = sum(self.meta_save.gems.values())
        return f"Золото: {self.meta_save.gold} | " + " | ".join(parts) + (
            f" | Камни: {total_gems}"
        )

    def _socket_disabled(self) -> bool:
        character_id = self.selected_character.id
        if self.meta_save.socketed_gem(character_id):
            return not self.meta_save.can_upgrade_gem(character_id)
        return sum(self.meta_save.gems.values()) < 1

    def _click_socket(self):
        character_id = self.selected_character.id
        if self.meta_save.socketed_gem(character_id):
            changed = self.meta_save.upgrade_gem(character_id)
        elif self.choosing_gem:
            # Повторный клик по сокету отменяет выбор камня
            self.choosing_gem = False
            changed = False
        else:
            owned = self._owned_gem_ids()
            if len(owned) == 1:
                # Один тип камней - вставляем сразу
                changed = self.meta_save.socket_gem(character_id, owned[0])
            else:
                # Несколько типов - открывает выбор камня
                self.choosing_gem = True
                changed = False
        if changed:
            self.meta_save.save()
        self._build_buttons()

    def _pick_gem(self, gem_id: str):
        """Вставить выбранный в ряду выбора камень в сокет героя"""
        self.choosing_gem = False
        if self.meta_save.socket_gem(self.selected_character.id, gem_id):
            self.meta_save.save()
        self._build_buttons()

    def _click_replace(self):
        """Снять вставленный камень (с возвратом) и открыть выбор нового"""
        if not self.meta_save.unsocket_gem(self.selected_character.id):
            return
        self.choosing_gem = True
        self.meta_save.save()
        self._build_buttons()

    def _socket_lines(self, character_id: str) -> list[str]:
        """Строки текста внутри кубика сокета"""
        socketed = self.meta_save.socketed_gem(character_id)
        if not socketed:
            if self.choosing_gem:
                return ["Самоцвет", "Выберите камень"]
            return ["Самоцвет", "Пусто"]

        gem_id, level = socketed
        if level >= FIRE_MAX_LEVEL:
            return [f"{GEM_UI_NAMES[gem_id]} ур.{level}", "МАКС"]

        count, gold = gem_upgrade_cost(level)
        return [
            f"{GEM_UI_NAMES[gem_id]} ур.{level}",
            f"{count} камней+{gold}з",
        ]

    def _select_character(self, character):
        self.selected_character = character
        self.choosing_gem = False
        self._build_buttons()

    def run(self) -> bool:
        """False - приложение закрывают крестом в подменю"""
        super().run()
        return self.app_running

    def _open_salvage(self):
        """Открыть меню разбора предметов; после выхода - перестроиться"""
        if not SalvageMenu(self.meta_save).run():
            # Крест окна в подменю - закрываем приложение
            self.app_running = False
            self.active = False
        self._build_buttons()

    def _open_reroll(self):
        """Открыть меню реролла аффиксов; после выхода - перестроиться"""
        if not RerollMenu(self.meta_save).run():
            self.app_running = False
            self.active = False
        self._build_buttons()

    def _click_slot(self, slot_id: str):
        """Клик по занятому слоту: снять предмет в пул инвентаря"""
        if self.meta_save.unequip_item(self.selected_character.id, slot_id):
            self.meta_save.save()
        self._build_buttons()

    def _click_item(self, uid: int):
        """Клик по предмету пула: надеть его в свой слот на героя.

        Предмет не подходит (занят в другом месте и т.п.) - без действий.
        Третья легендарка на героя не надевается - показываем подсказку.
        """
        equipped = self.meta_save.equip_item(self.selected_character.id, uid)
        if equipped:
            self.meta_save.save()
        self._build_buttons()
        if not equipped:
            item = next(
                (
                    item
                    for item in self.meta_save.inventory
                    if item.uid == uid
                ),
                None,
            )
            if item is not None and item.legendary_power:
                self.hint = (
                    f"Максимум {MAX_LEGENDARY_POWERS} "
                    "легендарных свойства"
                )

    def _affix_line(self, affix) -> str:
        """Строка аффикса: короткое имя стата, затем значение"""
        short = AFFIX_STAT_NAMES[affix.stat_id][1]
        if affix.stat_id not in PERCENT_STATS:
            return f"{short} +{affix.value:g}"
        if affix.stat_id == "cooldown":
            # Откат применяется отрицательно - показываем снижение
            return f"{short} -{affix.value * 100:g}%"
        return f"{short} +{affix.value * 100:g}%"

    def _legendary_line(self, item) -> str | None:
        """Строка легендарного эффекта предмета (None - не легендарка)"""
        if not item.legendary_power:
            return None
        return f"★ {LEGENDARY_POWERS[item.legendary_power].name}"

    def _slot_content(self, slot_id: str) -> tuple[list[str], object | None]:
        """Строки кубика слота и редкость надетого предмета (None - пусто)"""
        slot = ALL_SLOTS[slot_id]
        item = self.meta_save.equipped_item(
            self.selected_character.id, slot_id
        )
        if item is None:
            return [slot.short_name, "Пусто"], None
        rarity = RARITY_BY_ID[item.rarity]
        lines = [slot.short_name, item_display_name(item)]
        lines.extend(self._affix_line(affix) for affix in sorted_affixes(item))
        legendary_line = self._legendary_line(item)
        if legendary_line:
            lines.append(legendary_line)
        return lines, rarity

    def _item_lines(self, item) -> tuple[list[str], object]:
        """Строки ряда пула: имя с редкостью и аффиксы предмета"""
        rarity = RARITY_BY_ID[item.rarity]
        lines = [f"{item_display_name(item)} [{rarity.name}]"]
        lines.extend(self._affix_line(affix) for affix in sorted_affixes(item))
        legendary_line = self._legendary_line(item)
        if legendary_line:
            lines.append(legendary_line)
        return lines, rarity

    def _bonus_totals(self) -> dict[str, float]:
        """Сумма аффиксов надетых предметов героя по каждому стату"""
        totals: dict[str, float] = {}
        for item in self.meta_save.item_equipped.get(
            self.selected_character.id, {}
        ).values():
            for affix in item.affixes:
                totals[affix.stat_id] = (
                    totals.get(affix.stat_id, 0) + affix.value
                )
        return totals

    def _bonus_lines(self) -> list[str]:
        """Строки панели бонусов: суммированные статы экипировки"""
        totals = self._bonus_totals()
        if not totals:
            return ["Нет бонусов"]
        lines = []
        for stat_id in STAT_ORDER:
            if stat_id not in totals:
                continue
            total = totals[stat_id]
            short = AFFIX_STAT_NAMES[stat_id][1]
            if stat_id == "cooldown":
                # Откат применяется отрицательно - показываем снижение
                lines.append(f"{short} -{total * 100:g}%")
            elif stat_id in PERCENT_STATS:
                lines.append(f"{short} +{total * 100:g}%")
            else:
                lines.append(f"{short} +{total:g}")
        return lines

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_slot_contents(screen)
        self._draw_pool(screen)
        self._draw_socket_content(screen)
        self._draw_bonus_panel(screen)
        self._draw_hint(screen)

    def _draw_hint(self, screen):
        """Подсказка отказа (лимит легендарок) над пулом инвентаря"""
        if not self.hint:
            return
        surface = self.tiny_font.render(self.hint, True, (255, 120, 120))
        screen.blit(surface, (POOL_X, POOL_FIRST_Y - 18))

    def _draw_bonus_panel(self, screen):
        """Суммарные бонусы экипировки слева от манекена"""
        title = self.slot_font.render("Бонусы героя", True, (255, 255, 255))
        screen.blit(title, (BONUS_X, BONUS_Y))

        line_y = BONUS_Y + title.get_height() + 4
        for line in self._bonus_lines():
            surface = self.tiny_font.render(line, True, (200, 200, 200))
            screen.blit(surface, (BONUS_X, line_y))
            line_y += surface.get_height() + BONUS_LINE_STEP

    def _draw_socket_content(self, screen):
        rect = pygame.Rect(*SOCKET_RECT)
        character_id = self.selected_character.id
        socketed = self.meta_save.socketed_gem(character_id)
        dimmed = self._socket_button.disabled
        lines = self._socket_lines(character_id)

        if socketed:
            gem_id, _level = socketed
            icon = get_image(GEM_SPRITES[gem_id], (32, 32))
            watermark = pygame.transform.scale(icon, (36, 36))
            watermark.set_alpha(90)
            screen.blit(watermark, (rect.centerx - 18, rect.centery - 18))

        name_color = (120, 120, 120) if dimmed else (255, 255, 255)
        name = self.slot_font.render(lines[0], True, name_color)
        screen.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 3))

        line_color = (100, 100, 100) if dimmed else (170, 170, 170)
        rendered = [
            self.tiny_font.render(line, True, line_color)
            for line in lines[1:]
        ]
        total_height = (
            sum(surface.get_height() for surface in rendered)
            + 2 * (len(rendered) - 1)
        )
        line_y = rect.bottom - 3 - total_height
        for surface in rendered:
            screen.blit(
                surface,
                (rect.centerx - surface.get_width() // 2, line_y),
            )
            line_y += surface.get_height() + 2

    def _draw_slot_contents(self, screen):
        for slot_id, x, y, width, height in SLOT_LAYOUT:
            rect = pygame.Rect(x, y, width, height)
            lines, rarity = self._slot_content(slot_id)

            # Рамка кубика цветом редкости: занятый слот виден сразу
            if rarity is not None:
                pygame.draw.rect(screen, rarity.color, rect, 2)

            # Имя слота сверху
            name = self.slot_font.render(lines[0], True, (255, 255, 255))
            screen.blit(
                name, (rect.centerx - name.get_width() // 2, rect.y + 2)
            )

            # Предмет и аффиксы в цвете редкости; пустой слот - серым
            line_color = (
                rarity.color if rarity is not None else (120, 120, 120)
            )
            line_y = rect.y + 21
            for line in lines[1:]:
                surface = self.tiny_font.render(line, True, line_color)
                screen.blit(
                    surface,
                    (rect.centerx - surface.get_width() // 2, line_y),
                )
                line_y += surface.get_height() + 2

    def _draw_pool(self, screen):
        for item in self.meta_save.inventory[:POOL_MAX_ROWS]:
            rect = self._pool_buttons[item.uid].rect
            lines, rarity = self._item_lines(item)
            line_y = rect.y + 3
            for line in lines:
                surface = self.tiny_font.render(line, True, rarity.color)
                screen.blit(surface, (rect.x + 6, line_y))
                line_y += surface.get_height() + 1
