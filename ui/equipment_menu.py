import pygame

from assets.cache import get_image
from entities.equipment_art import get_equipment_icon
from meta.characters import CHARACTERS
from meta.equipment import (
    ARMOR_MATERIALS,
    EQUIPMENT_SLOT_IDS,
    EQUIPMENT_SLOTS,
    EQUIPMENT_STATS,
    MAX_EQUIPMENT_LEVEL,
    NOT_IMPLEMENTED_SLOTS,
    tier_for_level,
    upgrade_cost,
)
from settings import (
    FIRE_MAX_LEVEL,
    GEM_IDS,
    GEM_SPRITES,
    GEM_UI_NAMES,
    PROJECTILE_BONUS_EVERY_LEVELS,
    SCREEN_WIDTH,
    gem_upgrade_cost,
)
from ui.button import Button
from ui.button_menu import ButtonMenu


# Раскладка слотов-манекена в стиле Diablo 3: три ровные колонны,
# у каждого слота свой размер как на манекене: шлем почти квадрат,
# тело длинное, поножи/обувь средние, оружие вытянутое, перчатки
# на одном уровне с наручами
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

ALL_SLOTS = {slot.id: slot for slot in EQUIPMENT_SLOTS + NOT_IMPLEMENTED_SLOTS}

# Кубик сокета самоцвета - под слотом оружия
SOCKET_RECT = (205, 496, 96, 56)

# Ряд выбора камня: клетки под сокетом, когда камней несколько типов
GEM_CHOICE_CELL_WIDTH = 104
GEM_CHOICE_CELL_HEIGHT = 40
GEM_CHOICE_Y = 446


class EquipmentMenu(ButtonMenu):
    """Экипировка героя: манекен в стиле D3, проточка кусками и золотом.

    Вся информация слота - внутри его кубика: имя, уровень,
    цена следующей проточки и прирост стата. Иконка предмета
    в цвете тира - фоном кубика, рамка кубика - тоже в цвете тира:
    редкость видна сразу.
    """

    def __init__(self, meta_save):
        super().__init__("ЭКИПИРОВКА")
        self.meta_save = meta_save
        self.selected_character = CHARACTERS[0]
        # Выбор появляется после клика: по умолчанию ничего не подсвечено
        self.selected_slot = None
        # Выбор типа камня для пустого сокета (несколько типов камней)
        self.choosing_gem = False
        # Шрифты кубиков: имя покрупнее, служебные строки мелкие
        self.slot_font = pygame.font.Font(None, 22)
        self.tiny_font = pygame.font.Font(None, 14)
        self._slot_buttons: dict[str, Button] = {}
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._slot_buttons = {}

        # Ряд выбора героя: 4 узких ячейки, чтобы герои влезли в экран
        hero_cell_width, hero_cell_gap = 170, 25
        grid_x = SCREEN_WIDTH // 2 - (
            4 * hero_cell_width + 3 * hero_cell_gap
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

        # Кубики слотов манекена: реализованные прокачиваются кликом,
        # остальные серые и заблокированы; текст рисуется поверх кнопки
        for slot_id, x, y, width, height in SLOT_LAYOUT:
            slot = ALL_SLOTS[slot_id]
            if slot_id in EQUIPMENT_SLOT_IDS:
                affordable = self.meta_save.can_upgrade_equipment(
                    self.selected_character.id, slot_id
                )
                level = self.meta_save.equipment_level(
                    self.selected_character.id, slot_id
                )
                disabled = level >= MAX_EQUIPMENT_LEVEL or not affordable
                on_click = lambda picked=slot_id: self._click_slot(picked)
            else:
                disabled = True
                on_click = lambda: None

            button = self.make_button(
                x,
                y,
                width,
                height,
                "",
                on_click,
                disabled=disabled,
                selected=self.selected_slot == slot_id,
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

        self.buttons.append(
            self.make_button(640, 540, 140, 36, "Назад", self.go_back)
        )

    def _owned_gem_ids(self) -> list[str]:
        """Типы камней в наличии, по возрастанию имени"""
        return [
            gem_id
            for gem_id in sorted(GEM_IDS)
            if self.meta_save.gems.get(gem_id, 0) > 0
        ]

    def _materials_label(self) -> str:
        counts = [
            self.meta_save.materials.get(material.id, 0)
            for material in ARMOR_MATERIALS.values()
        ]
        total_gems = sum(self.meta_save.gems.values())
        return (
            f"Золото: {self.meta_save.gold} | Синие: {counts[0]} | "
            f"Фиолетовые: {counts[1]} | Оранжевые: {counts[2]} | "
            f"Камни: {total_gems}"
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
                # Несколько типов - открываем выбор камня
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

    def _click_slot(self, slot_id: str):
        self.selected_slot = slot_id
        if self.meta_save.upgrade_equipment(self.selected_character.id, slot_id):
            self.meta_save.save()
        self._build_buttons()

    def _stat_value(self, slot_id: str, level: int) -> str:
        """Текущий показатель стата - что даёт эта экипировка сейчас"""
        stat = EQUIPMENT_STATS[slot_id]
        unit = stat.get("unit")
        if unit == "projectiles":
            count = stat["per_level"] * (
                level // PROJECTILE_BONUS_EVERY_LEVELS
            )
            if count == 1:
                word = "снаряд"
            elif 2 <= count <= 4:
                word = "снаряда"
            else:
                word = "снарядов"
            return f"+{count:g} {word}"

        total = stat["per_level"] * level
        if unit == "percent":
            return f"{total * 100:g}% {stat['short']}"
        return f"+{total:g} {stat['short']}"

    def _slot_lines(self, slot_id: str) -> list[str]:
        """Строки текста внутри кубика слота (компактно, для узкого кубика)"""
        slot = ALL_SLOTS[slot_id]
        if slot_id not in EQUIPMENT_SLOT_IDS:
            return [slot.short_name, "в разработке"]

        level = self.meta_save.equipment_level(
            self.selected_character.id, slot_id
        )
        stat_line = self._stat_value(slot_id, level)
        if level >= MAX_EQUIPMENT_LEVEL:
            return [slot.short_name, stat_line, "МАКС"]

        material_id, count, gold = upgrade_cost(level)
        material = ARMOR_MATERIALS[material_id]
        return [
            slot.short_name,
            stat_line,
            f"{count} {material.short_name}+{gold}з",
        ]

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_slot_contents(screen)
        self._draw_socket_content(screen)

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
            button = self._slot_buttons[slot_id]
            dimmed = button.disabled
            lines = self._slot_lines(slot_id)

            # Иконка предмета в цвете тира - фон кубика
            if slot_id in EQUIPMENT_SLOT_IDS:
                level = self.meta_save.equipment_level(
                    self.selected_character.id, slot_id
                )
                tier = tier_for_level(level)
                icon = get_equipment_icon(slot_id, tier.color)
                watermark = pygame.transform.scale(icon, (44, 44))
                watermark.set_alpha(90)
                screen.blit(
                    watermark,
                    (rect.centerx - 22, rect.centery - 22),
                )

                # Рамка кубика - цветом тира редкости: толще при
                # наведении/выборе, чтобы фидбек не терялся
                border_width = 4 if button.selected else (
                    3 if button.hovered else 2
                )
                pygame.draw.rect(screen, tier.color, rect, border_width)

            # Имя слота сверху
            name_color = (120, 120, 120) if dimmed else (255, 255, 255)
            name = self.slot_font.render(lines[0], True, name_color)
            screen.blit(
                name, (rect.centerx - name.get_width() // 2, rect.y + 3)
            )

            # Служебные строки у нижнего края: кладём от последней строки
            # вверх по фактической высоте текста, чтобы ничего не вылезало
            line_color = (100, 100, 100) if dimmed else (170, 170, 170)
            rendered = [
                self.tiny_font.render(line, True, line_color)
                for line in lines[1:]
            ]
            total_height = sum(
                surface.get_height() for surface in rendered
            ) + 2 * (len(rendered) - 1)
            line_y = rect.bottom - 3 - total_height
            for surface in rendered:
                screen.blit(
                    surface,
                    (rect.centerx - surface.get_width() // 2, line_y),
                )
                line_y += surface.get_height() + 2
