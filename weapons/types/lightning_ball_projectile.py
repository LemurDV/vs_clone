import math
import random

import pygame

from settings import BLUE, ENEMY_HALF_SIZE_MARGIN


class LightningBallProjectile:
    """Шар молний: летит по прямой в случайном направлении (без наведения),
    бьёт первого задетого врага (цепную молнию запускает оружие) и гаснет,
    пролетев максимальную дистанцию."""

    def __init__(self, x, y, angle, damage, speed, max_distance):
        self.x = float(x)
        self.y = float(y)
        self.velocity_x = math.cos(angle) * speed
        self.velocity_y = math.sin(angle) * speed
        self.speed = speed
        self.damage = damage
        self.max_distance = max_distance
        self.distance_traveled = 0.0
        self.color = BLUE
        self.radius = 10  # Больше обычной пули
        self.rect = pygame.Rect(x - 10, y - 10, 20, 20)
        self.pulse_time = 0  # Для пульсации
        self.active = True
        self.hit_enemies = set()

    def update_position(self):
        """Движение по прямому вектору, заданному в момент выстрела"""
        if not self.active:
            return
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.distance_traveled += self.speed
        self.rect.center = (int(self.x), int(self.y))
        if self.distance_traveled >= self.max_distance:
            self.active = False

    def find_hits(self, grid) -> list:
        """Враги, которых шар задел в этом кадре (без повторов)"""
        candidates = grid.query(
            self.x, self.y, self.radius + ENEMY_HALF_SIZE_MARGIN
        )
        hits = []
        for enemy in candidates:
            if not enemy.active or enemy in self.hit_enemies:
                continue
            if (
                math.hypot(
                    enemy.rect.centerx - self.x, enemy.rect.centery - self.y
                )
                <= self.radius + enemy.radius
            ):
                self.hit_enemies.add(enemy)
                hits.append(enemy)
        return hits

    def draw(self, screen, camera):
        """Рисуем шар молнии с эффектом пульсации"""
        if not self.active:
            return

        self.pulse_time += 1
        screen_x, screen_y = camera.apply_point(self.x, self.y)

        # Пульсирующий радиус
        pulse_radius = self.radius + math.sin(self.pulse_time * 0.2) * 2

        # Основной шар
        pygame.draw.circle(
            screen,
            self.color,
            (int(screen_x), int(screen_y)),
            int(pulse_radius),
        )

        # Внутреннее свечение
        inner_color = (
            min(255, self.color[0] + 100),
            min(255, self.color[1] + 100),
            min(255, self.color[2] + 100),
        )
        pygame.draw.circle(
            screen,
            inner_color,
            (int(screen_x), int(screen_y)),
            int(pulse_radius * 0.6),
        )

        # Электрические искры (случайные точки вокруг)
        for _ in range(5):
            angle = random.random() * math.pi * 2
            distance = pulse_radius + random.randint(2, 8)
            spark_x = screen_x + math.cos(angle) * distance
            spark_y = screen_y + math.sin(angle) * distance

            pygame.draw.circle(
                screen, (255, 255, 200), (int(spark_x), int(spark_y)), 1
            )
