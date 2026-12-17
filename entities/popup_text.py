import pygame

from settings import CRIT, RED


# Общий кэш шрифтов: один экземпляр на размер
_fonts = {}


def _get_font(size):
    font = _fonts.get(size)
    if font is None:
        font = pygame.font.Font(None, size)
        _fonts[size] = font
    return font


class PopupText:
    def __init__(
        self,
        x,
        y,
        text,
        color=RED,
        lifetime=800,
        speed: float = 1.0,
        font=28,
        active=True,
        is_critical=False,
    ):
        self.x = x
        self.y = y
        self.text = str(text)
        self.lifetime = lifetime
        self.creation_time = pygame.time.get_ticks()
        self.speed = speed
        self.active = active
        self.is_critical = is_critical
        self.alpha = 255

        # Крит заметно крупнее и светлее обычного урона, чтобы не терялся
        font_size = font if not is_critical else 40
        if is_critical:
            color = CRIT
        self.base_color = color

        # Рендерим текст один раз при создании
        self.surface = _get_font(font_size).render(self.text, True, color)

    def update(self):
        current_time = pygame.time.get_ticks()
        elapsed = current_time - self.creation_time

        if elapsed > self.lifetime:
            self.active = False
            return

        # Всплытие вверх
        self.y -= self.speed

        # Плавное затухание
        progress = elapsed / self.lifetime
        self.alpha = int(255 * (1 - progress))

    def draw(self, screen, camera):
        if not self.active:
            return

        self.surface.set_alpha(self.alpha)

        # Рисуем
        screen.blit(
            self.surface,
            camera.apply_point(
                self.x - self.surface.get_width() // 2,
                self.y - self.surface.get_height() // 2,
            ),
        )
