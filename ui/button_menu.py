import pygame

from settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, YELLOW
from ui.button import Button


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
