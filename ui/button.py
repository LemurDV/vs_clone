import pygame


SELECTED_BORDER = (90, 140, 220)
SELECTED_FILL = (35, 55, 100)


class Button:
    """Кликабельная кнопка меню: прямоугольник, подпись, колбэк.

    Опциональная иконка рисуется слева, подпись сдвигается вправо.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        on_click,
        disabled: bool = False,
        hint: str = "",
        selected: bool = False,
        icon: pygame.Surface | None = None,
        small: bool = False,
    ):
        self.rect = rect
        self.label = label
        self.on_click = on_click
        self.disabled = disabled
        self.hint = hint  # подпись второй строкой (серым)
        self.selected = selected  # спокойный синий у выбранного варианта
        self.icon = icon
        self.small = small  # подпись мелким шрифтом (узкие кнопки)
        self.hovered = False

    def handle_mouse_motion(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def handle_mouse_click(self, mouse_pos, button) -> bool:
        if button != 1 or self.disabled:
            return False
        if not self.rect.collidepoint(mouse_pos):
            return False
        self.on_click()
        return True

    def draw(self, screen, font, small_font):
        border_color = (90, 90, 90)
        label_color = (120, 120, 120)
        fill_color = (20, 20, 20, 120)
        if self.selected:
            border_color = SELECTED_BORDER
            fill_color = SELECTED_FILL
            label_color = (255, 255, 255)
        elif not self.disabled:
            border_color = (255, 255, 0) if self.hovered else (255, 255, 255)
            label_color = (255, 255, 255)

        pygame.draw.rect(screen, fill_color, self.rect)
        pygame.draw.rect(screen, border_color, self.rect, 2)

        # Иконка слева, подпись сдвигается в оставшееся место
        icon_offset = 0
        if self.icon:
            icon_offset = self.icon.get_width() + 6
            screen.blit(
                self.icon,
                (
                    self.rect.x + 4,
                    self.rect.centery - self.icon.get_height() // 2,
                ),
            )

        label = (small_font if self.small else font).render(
            self.label, True, label_color
        )
        label_y = (
            self.rect.y + 5
            if self.hint
            else self.rect.centery - label.get_height() // 2
        )
        if self.hint:
            hint = small_font.render(self.hint, True, (150, 150, 150))
            screen.blit(
                hint,
                (
                    self.rect.centerx + icon_offset // 2
                    - hint.get_width() // 2,
                    self.rect.y + 22,
                ),
            )
        screen.blit(
            label,
            (
                self.rect.centerx + icon_offset // 2
                - label.get_width() // 2,
                label_y,
            ),
        )
