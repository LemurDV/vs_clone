import pygame

from settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, YELLOW
from ui.button import Button


class ScrollablePool:
    """Скролл пула предметов: колесо мыши и кнопки «▲/▼».

    Подкласс задаёт pool_items() (полный список предметов пула) и
    pool_max_rows (сколько рядов видно). _pool_window отдаёт видимое
    окно списка, _scroll_pool листает с клампом и пересборкой кнопок.
    Колесо листает пул в любом месте меню (кроме состояний без пула -
    переопредели _pool_visible).
    """

    pool_offset: int = 0
    pool_max_rows: int = 5

    def pool_items(self) -> list:
        """Полный список предметов пула - переопределяется"""
        raise NotImplementedError

    def _build_buttons(self):
        """Пересборка кнопок меню - переопределяется (обычно в ButtonMenu)"""
        raise NotImplementedError

    def _pool_visible(self) -> bool:
        """Пул сейчас на экране (в реролле скрыт на шаге выбора аффикса)"""
        return True

    def _pool_window(self) -> list:
        """Видимое окно пула: pool_max_rows рядов от pool_offset"""
        self._clamp_pool_offset()
        return self.pool_items()[
            self.pool_offset : self.pool_offset + self.pool_max_rows
        ]

    def _clamp_pool_offset(self):
        """Смещение не выходит за границы списка"""
        max_offset = max(0, len(self.pool_items()) - self.pool_max_rows)
        self.pool_offset = max(0, min(self.pool_offset, max_offset))

    def _scroll_pool(self, delta: int):
        """Листнуть пул на delta рядов; пересборка при прокрутке"""
        if not self._pool_visible():
            return
        self._clamp_pool_offset()
        max_offset = max(0, len(self.pool_items()) - self.pool_max_rows)
        new_offset = max(0, min(self.pool_offset + delta, max_offset))
        if new_offset != self.pool_offset:
            self.pool_offset = new_offset
            self._build_buttons()

    def handle_pool_wheel(self, event) -> bool:
        """Обработка колеса мыши; True - событие поглощено"""
        if event.type == pygame.MOUSEWHEEL:
            # Колесо вверх - к началу списка
            self._scroll_pool(-event.y)
            return True
        return False

    def _pool_scroll_buttons(self, x: int, y_top: int, row_step: int) -> list:
        """Кнопки «▲/▼» столбцом у пула; пусто, если листать нечего"""
        if len(self.pool_items()) <= self.pool_max_rows:
            return []
        return [
            self.make_button(
                x, y_top, 22, 32, "▲",
                lambda: self._scroll_pool(-1), small=True,
            ),
            self.make_button(
                x, y_top + (self.pool_max_rows - 1) * row_step, 22, 32, "▼",
                lambda: self._scroll_pool(1), small=True,
            ),
        ]

    def _pool_indicator(self) -> str | None:
        """Диапазон видимых предметов («1–5 из 12»); None - листать нечего"""
        total = len(self.pool_items())
        if total <= self.pool_max_rows:
            return None
        start = self.pool_offset + 1
        end = min(self.pool_offset + self.pool_max_rows, total)
        return f"{start}-{end} из {total}"

    def _draw_pool_indicator(
        self, screen, col_x: int, y_top: int, row_step: int
    ):
        """Подпись диапазона под кнопкой «▼»: «1-5» / «из 12» (две строки)"""
        if not self._pool_indicator():
            return
        total = len(self.pool_items())
        end = min(self.pool_offset + self.pool_max_rows, total)
        y = y_top + (self.pool_max_rows - 1) * row_step + 36
        for line in (f"{self.pool_offset + 1}-{end}", f"из {total}"):
            surface = self.tiny_font.render(line, True, (170, 170, 170))
            screen.blit(surface, (col_x - 6, y))
            y += surface.get_height() + 1


class ButtonMenu:
    """База для меню на кнопках: фон, заголовок, золото, список кнопок.

    Подклассы заполняют self.buttons в _build_buttons и задают
    поведение выбора. run() возвращает False, если приложение
    закрывают крестом окна.
    """

    def __init__(self, title):
        self.title = title
        self.buttons: list[Button] = []
        self.active = True
        self.font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 17)
        self.gold_label = ""

    def run(self) -> bool:
        screen = pygame.display.get_surface()
        clock = pygame.time.Clock()
        while self.active:
            quit_requested = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    quit_requested = True
                    break
                self.handle_event(event)

            if quit_requested:
                self.active = False
                return False

            self.draw(screen)
            pygame.display.flip()
            clock.tick(FPS)

        return True

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            for button in self.buttons:
                button.handle_mouse_motion(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            for button in self.buttons:
                if button.handle_mouse_click(event.pos, event.button):
                    break
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.go_back()

    def go_back(self):
        """Выход из меню (по ESC или кнопке) - переопределяется"""
        self.active = False

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)

    def _draw_background(self, screen):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        title = self.font.render(self.title, True, YELLOW)
        screen.blit(
            title,
            (SCREEN_WIDTH // 2 - title.get_width() // 2, 60),
        )

        if self.gold_label:
            gold = self.small_font.render(self.gold_label, True, YELLOW)
            screen.blit(gold, (SCREEN_WIDTH // 2 - gold.get_width() // 2, 110))

    @staticmethod
    def make_button(
        x,
        y,
        width,
        height,
        label,
        on_click,
        disabled=False,
        hint="",
        selected=False,
        icon=None,
        small=False,
    ):
        return Button(
            pygame.Rect(x, y, width, height),
            label,
            on_click,
            disabled=disabled,
            hint=hint,
            selected=selected,
            icon=icon,
            small=small,
        )
