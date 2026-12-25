import pygame

from settings import GREEN, SCREEN_HEIGHT, SCREEN_WIDTH, WHITE, YELLOW
from ui.weapon_type_icons import draw_weapon_type_icon


class BaseMenu:
    """Базовый класс для меню выбора"""

    def __init__(self, game, title, on_select=None):
        self.game = game
        self.title = title
        self.on_select = on_select
        self.active = False
        self.options = []
        self.selected_option = 0
        self.hovered_option = -1
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 20)
        self.last_key_time = 0
        self.key_delay = 200

    def show(self, options):
        """Показать меню с указанными опциями"""
        self.active = True
        self.options = options
        self.selected_option = 0
        self.hovered_option = -1
        self.last_key_time = pygame.time.get_ticks()

    def hide(self):
        """Скрыть меню"""
        self.active = False
        self.options = []
        self.selected_option = 0
        self.hovered_option = -1

    def handle_keydown(self, key):
        """Обработка нажатия клавиши - общая логика"""
        current_time = pygame.time.get_ticks()
        if current_time - self.last_key_time < self.key_delay:
            return

        self.last_key_time = current_time

        # Навигация
        if key == pygame.K_UP:
            self.selected_option = max(0, self.selected_option - 1)
        elif key == pygame.K_DOWN:
            self.selected_option = min(
                len(self.options) - 1, self.selected_option + 1
            )

        # Выбор с помощью клавиш 1-3 или Enter
        if key == pygame.K_RETURN:
            self.select_option(self.selected_option)
        elif key == pygame.K_1 and len(self.options) > 0:
            self.select_option(0)
        elif key == pygame.K_2 and len(self.options) > 1:
            self.select_option(1)
        elif key == pygame.K_3 and len(self.options) > 2:
            self.select_option(2)

    def handle_mouse_click(self, mouse_pos, button):
        """Обработка клика мыши - общая логика"""
        if button == 1:  # Левая кнопка мыши
            for i in range(len(self.options)):
                option_rect = self.get_option_rect(i)
                if option_rect.collidepoint(mouse_pos):
                    self.select_option(i)
                    break

    def handle_mouse_motion(self, mouse_pos):
        """Обработка движения мыши - общая логика"""
        for i in range(len(self.options)):
            option_rect = self.get_option_rect(i)
            if option_rect.collidepoint(mouse_pos):
                self.hovered_option = i
                self.selected_option = i  # Синхронизируем выбор с наведением
                break
        else:
            self.hovered_option = -1

    def get_option_rect(self, index):
        """Получить прямоугольник опции по индексу - общая логика"""
        y_pos = 190 + index * 74
        return pygame.Rect(SCREEN_WIDTH // 2 - 160, y_pos, 320, 60)

    def select_option(self, index):
        """Выбрать опцию - должен быть переопределен в подклассах"""
        raise NotImplementedError(
            "Метод select_option должен быть переопределен"
        )

    def _draw_background(self, screen):
        """Отрисовка фона меню"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        # Заголовок
        title = self.font.render(self.title, True, YELLOW)
        screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 100))

    def _draw_option(self, screen, i, option):
        """Отрисовка одной опции"""
        y_pos = 190 + i * 74
        is_selected = i == self.selected_option
        is_hovered = i == self.hovered_option

        # Цвет рамки
        if is_selected or is_hovered:
            color = YELLOW
            border_width = 4
        else:
            color = WHITE
            border_width = 2

        # Рамка
        option_rect = pygame.Rect(SCREEN_WIDTH // 2 - 160, y_pos, 320, 60)
        pygame.draw.rect(screen, color, option_rect, border_width)

        # Полупрозрачный фон для опции при наведении
        if is_hovered:
            hover_bg = pygame.Surface(
                (option_rect.width - 4, option_rect.height - 4),
                pygame.SRCALPHA,
            )
            hover_bg.fill((255, 255, 255, 30))
            screen.blit(hover_bg, (option_rect.x + 2, option_rect.y + 2))

        # Изображение (если есть)
        if hasattr(option, "image") and option.image:
            img_x = SCREEN_WIDTH // 2 - 150
            img_y = y_pos + 14
            screen.blit(option.image, (img_x, img_y))

        # Текст
        name_text = self.font.render(f"{option.name}", True, color)
        hotkey_text = self.small_font.render(f"[{i + 1}]", True, GREEN)

        text_offset = 40 if hasattr(option, "image") and option.image else 0
        screen.blit(
            name_text, (SCREEN_WIDTH // 2 - 140 + text_offset, y_pos + 10)
        )
        screen.blit(hotkey_text, (SCREEN_WIDTH // 2 - 180, y_pos + 24))

        # Микро-иконка категории оружия (снаряды/ауры/ближний бой/лучи)
        weapon_type = getattr(option, "weapon_type", None)
        if weapon_type is not None:
            draw_weapon_type_icon(
                screen, weapon_type, option_rect.right - 28, y_pos + 8
            )

        # Описание: перенос на строки, если не влезает в карточку
        desc_x = SCREEN_WIDTH // 2 - 140 + text_offset
        max_desc_width = SCREEN_WIDTH // 2 + 160 - desc_x
        y_desc = y_pos + 30
        for line in self._wrap_text(f"{option.description}", max_desc_width):
            desc_text = self.small_font.render(line, True, WHITE)
            screen.blit(desc_text, (desc_x, y_desc))
            y_desc += 15

    def _wrap_text(self, text, max_width):
        """Перенос текста по словам под заданную ширину (до 2 строк)"""
        words = text.split()
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if self.small_font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines[:2]

    def _draw_instructions(self, screen):
        """Отрисовка инструкций"""
        instr_lines = [
            "Используйте ↑↓ для навигации, Enter или 1-3 для выбора",
            "Или кликните мышью по нужному улучшению",
        ]

        for j, line in enumerate(instr_lines):
            instr_text = self.small_font.render(line, True, WHITE)
            screen.blit(
                instr_text,
                (
                    SCREEN_WIDTH // 2 - instr_text.get_width() // 2,
                    SCREEN_HEIGHT - 80 + j * 30,
                ),
            )

    def draw(self, screen):
        """Отрисовка меню - общая логика"""
        if not self.active or not self.options:
            return

        self._draw_background(screen)

        # Отображение опций
        for i, option in enumerate(self.options):
            self._draw_option(screen, i, option)

        self._draw_instructions(screen)
