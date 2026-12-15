import math

import pygame

from settings import RED


class EnemyProjectile:
    """Прямолинейный снаряд дальнобойного врага.

    Летит в точку, где был игрок в момент выстрела, - от него
    можно уворачиваться движением. Мировые координаты.
    """

    def __init__(
        self,
        x,
        y,
        target_x,
        target_y,
        damage,
        speed,
        max_distance,
        lifetime,
    ):
        self.x = float(x)
        self.y = float(y)
        self.damage = damage
        self.speed = speed
        self.max_distance = max_distance
        self.lifetime = lifetime
        self.radius = 6
        self.color = RED
        self.active = True
        self.traveled = 0.0
        self.creation_time = pygame.time.get_ticks()

        direction_x = target_x - x
        direction_y = target_y - y
        distance = max(0.1, math.hypot(direction_x, direction_y))
        self.direction_x = direction_x / distance
        self.direction_y = direction_y / distance

    def update(self, game):
        """Полёт, попадание в игрока, истечение дистанции/времени"""
        if not self.active:
            return

        self.x += self.direction_x * self.speed
        self.y += self.direction_y * self.speed
        self.traveled += self.speed

        if self.traveled >= self.max_distance:
            self.active = False
            return

        if pygame.time.get_ticks() - self.creation_time > self.lifetime:
            self.active = False
            return

        player = game.player
        if player and player.active:
            distance = math.hypot(
                player.rect.centerx - self.x, player.rect.centery - self.y
            )
            if distance <= self.radius + player.radius:
                player.take_damage(self.damage)
                self.active = False

    def draw(self, screen, camera):
        """Рисуем снаряд"""
        if not self.active:
            return

        center = camera.apply_point(self.x, self.y)
        pygame.draw.circle(
            screen, self.color, (int(center[0]), int(center[1])), self.radius
        )
        pygame.draw.circle(
            screen,
            (255, 120, 120),
            (int(center[0]), int(center[1])),
            self.radius // 2,
        )
