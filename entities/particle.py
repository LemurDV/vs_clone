import math
import random

import pygame


class Particle:
    """Простая круглая частица: разлетается и гаснет, сжимаясь.

    Отрисовка - сплошной круг с уменьшающимся радиусом (без альфы),
    чтобы массовые смерти не стоили лишних поверхностей.
    """

    def __init__(
        self,
        x,
        y,
        color,
        vx,
        vy,
        lifetime_ms,
        size,
        gravity=0.0,
        friction=0.92,
    ):
        self.x = x
        self.y = y
        self.color = color
        self.vx = vx
        self.vy = vy
        self.lifetime_ms = lifetime_ms
        self.size = size
        self.gravity = gravity
        self.friction = friction
        self.creation_time = pygame.time.get_ticks()
        self.active = True

    def update(self):
        elapsed = pygame.time.get_ticks() - self.creation_time
        if elapsed > self.lifetime_ms:
            self.active = False
            return

        self.x += self.vx
        self.y += self.vy
        # Трение гасит разлёт, гравитация тянет вниз (дым, обломки)
        self.vx *= self.friction
        self.vy = self.vy * self.friction + self.gravity

    def draw(self, screen, camera):
        if not self.active:
            return

        elapsed = pygame.time.get_ticks() - self.creation_time
        progress = min(1.0, elapsed / self.lifetime_ms)
        radius = max(1, int(self.size * (1 - progress)))

        sx, sy = camera.apply_point(self.x, self.y)
        pygame.draw.circle(screen, self.color, (int(sx), int(sy)), radius)


def random_direction():
    """Случайное направление как пара косинус/синус"""
    angle = random.uniform(0, 2 * math.pi)
    return math.cos(angle), math.sin(angle)
