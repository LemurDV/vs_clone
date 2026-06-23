import pygame

from settings import GREEN, WHITE, YELLOW


class BaseMenu:
    """Shared card menu for upgrades and elements."""

    def __init__(self, game, title):
        self.game = game
        self.title = title
        self.active = False
        self.options = []
        self.selected_option = 0
        self.hovered_option = -1
        self.font = pygame.font.Font(None, 34)
        self.small_font = pygame.font.Font(None, 22)
        self.last_key_time = 0
        self.key_delay = 200

    def show(self, options):
        self.active = True
        self.options = options
        self.selected_option = 0
        self.hovered_option = -1
        self.last_key_time = pygame.time.get_ticks()

    def hide(self):
        self.active = False
        self.options = []
        self.selected_option = 0
        self.hovered_option = -1

    def handle_keydown(self, key):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_key_time < self.key_delay:
            return

        self.last_key_time = current_time

        if key == pygame.K_UP:
            self.selected_option = max(0, self.selected_option - 1)
        elif key == pygame.K_DOWN:
            self.selected_option = min(
                len(self.options) - 1, self.selected_option + 1
            )

        if key == pygame.K_RETURN:
            self.select_option(self.selected_option)
        elif key == pygame.K_1 and len(self.options) > 0:
            self.select_option(0)
        elif key == pygame.K_2 and len(self.options) > 1:
            self.select_option(1)
        elif key == pygame.K_3 and len(self.options) > 2:
            self.select_option(2)

    def handle_mouse_click(self, mouse_pos, button):
        if button != 1:
            return

        for i in range(len(self.options)):
            if self.get_option_rect(i).collidepoint(mouse_pos):
                self.select_option(i)
                break

    def handle_mouse_motion(self, mouse_pos):
        for i in range(len(self.options)):
            if self.get_option_rect(i).collidepoint(mouse_pos):
                self.hovered_option = i
                self.selected_option = i
                break
        else:
            self.hovered_option = -1

    def get_option_rect(self, index):
        screen_width = self.game.screen_width
        y_pos = 168 + index * 96
        width = min(560, screen_width - 80)
        return pygame.Rect(screen_width // 2 - width // 2, y_pos, width, 82)

    def select_option(self, index):
        raise NotImplementedError("select_option must be implemented")

    def _draw_background(self, screen):
        overlay = pygame.Surface(
            (self.game.screen_width, self.game.screen_height), pygame.SRCALPHA
        )
        overlay.fill((0, 0, 0, 205))
        screen.blit(overlay, (0, 0))

        title = self.font.render(self.title, True, YELLOW)
        screen.blit(
            title, (self.game.screen_width // 2 - title.get_width() // 2, 86)
        )

    def _draw_option(self, screen, i, option):
        option_rect = self.get_option_rect(i)
        is_selected = i == self.selected_option
        is_hovered = i == self.hovered_option
        color = YELLOW if is_selected or is_hovered else WHITE
        bg_color = (255, 255, 255, 34) if is_hovered else (0, 0, 0, 115)
        border_width = 4 if is_selected or is_hovered else 2

        card_surface = pygame.Surface(option_rect.size, pygame.SRCALPHA)
        card_surface.fill(bg_color)
        screen.blit(card_surface, option_rect.topleft)
        pygame.draw.rect(screen, color, option_rect, border_width)

        if getattr(option, "image", None):
            screen.blit(option.image, (option_rect.x + 18, option_rect.y + 22))

        title = getattr(option, "name_ui", option.name)
        description = getattr(option, "description", "")
        preview = self._get_preview_text(option)
        text_x = option_rect.x + 64
        text_width = option_rect.width - 112

        self._draw_text_fit(title, self.font, color, text_x, option_rect.y + 10, text_width, screen)
        self._draw_text_fit(description, self.small_font, WHITE, text_x, option_rect.y + 42, text_width, screen)
        if preview:
            self._draw_text_fit(preview, self.small_font, (170, 230, 170), text_x, option_rect.y + 62, text_width, screen)

        hotkey_text = self.font.render(str(i + 1), True, GREEN)
        screen.blit(hotkey_text, (option_rect.right - 34, option_rect.y + 24))

    def _draw_text_fit(self, text, font, color, x, y, max_width, screen):
        text = str(text)
        if font.size(text)[0] <= max_width:
            surface = font.render(text, True, color)
        else:
            clipped = text
            while clipped and font.size(clipped + "...")[0] > max_width:
                clipped = clipped[:-1]
            surface = font.render(clipped + "...", True, color)
        screen.blit(surface, (x, y))

    def _get_preview_text(self, option):
        if hasattr(option, "get_preview"):
            return option.get_preview(self.game.player)
        return ""

    def _draw_instructions(self, screen):
        instr = self.small_font.render(
            "↑↓ или мышь - выбрать | Enter / 1-3 - подтвердить",
            True,
            WHITE,
        )
        screen.blit(
            instr,
            (
                self.game.screen_width // 2 - instr.get_width() // 2,
                self.game.screen_height - 66,
            ),
        )

    def draw(self, screen):
        if not self.active or not self.options:
            return

        self._draw_background(screen)
        for i, option in enumerate(self.options):
            self._draw_option(screen, i, option)
        self._draw_instructions(screen)
