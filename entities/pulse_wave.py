import pygame


class PulseWave:
    """Расширяющееся кольцо-волна от точки: визуализация AoE-пульсов.

    Кольцо растёт от четверти радиуса до полного и растворяется.
    Создаёт свою поверхность на каждый кадр отрисовки - пульсы редки
    (кап кулдауна), это дёшево.
    """

    def __init__(self, x, y, color, max_radius, duration_ms):
        self.x = x
        self.y = y
        self.color = color
        self.max_radius = max_radius
        self.duration_ms = duration_ms
        self.creation_time = pygame.time.get_ticks()
        self.active = True

    def update(self):
        if pygame.time.get_ticks() - self.creation_time > self.duration_ms:
            self.active = False

    def draw(self, screen, camera):
        progress = min(
            1.0,
            (pygame.time.get_ticks() - self.creation_time)
            / self.duration_ms,
        )
        radius = int(self.max_radius * (0.25 + 0.75 * progress))
        alpha = int(200 * (1 - progress))
        width = max(2, int(5 * (1 - progress)))

        padding = width + 2
        size = radius * 2 + padding * 2
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(
            surface,
            (*self.color, alpha),
            (size // 2, size // 2),
            radius,
            width,
        )
        sx, sy = camera.apply_point(self.x - radius - padding, self.y - radius - padding)
        screen.blit(surface, (sx, sy))
