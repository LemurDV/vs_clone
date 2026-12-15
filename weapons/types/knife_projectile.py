import math

import pygame

from settings import ENEMY_HALF_SIZE_MARGIN


KNIFE_LENGTH = 14
KNIFE_COLOR = (200, 200, 210)
KNIFE_EDGE_COLOR = (240, 240, 245)


class KnifeProjectile:
    """Метательный нож: летит по прямой с фиксированным направлением
    (без наведения), пробивает всех врагов на пути и исчезает,
    пролетев максимальную дистанцию."""

    def __init__(self, x, y, target_x, target_y, speed, max_distance):
        self.x = float(x)
        self.y = float(y)
        direction_x = target_x - x
        direction_y = target_y - y
        distance = max(0.1, math.hypot(direction_x, direction_y))
        self.velocity_x = direction_x / distance * speed
        self.velocity_y = direction_y / distance * speed
        self.speed = speed
        self.max_distance = max_distance
        self.distance_traveled = 0.0
        self.active = True
        self.hit_enemies = set()

    def update_position(self):
        """Движение по прямому вектору, заданному в момент броска"""
        if not self.active:
            return
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.distance_traveled += self.speed
        if self.distance_traveled >= self.max_distance:
            self.active = False

    def find_hits(self, grid) -> list:
        """Враги, которых нож задел в этом кадре (без повторов)"""
        candidates = grid.query(
            self.x, self.y, KNIFE_LENGTH // 2 + ENEMY_HALF_SIZE_MARGIN
        )
        hits = []
        for enemy in candidates:
            if not enemy.active or enemy in self.hit_enemies:
                continue
            if (
                math.hypot(
                    enemy.rect.centerx - self.x, enemy.rect.centery - self.y
                )
                <= KNIFE_LENGTH // 2 + enemy.radius
            ):
                self.hit_enemies.add(enemy)
                hits.append(enemy)
        return hits

    def draw(self, screen, camera):
        """Рисуем узкий клинок по направлению полёта"""
        if not self.active:
            return

        screen_x, screen_y = camera.apply_point(self.x, self.y)
        angle = math.atan2(self.velocity_y, self.velocity_x)
        tip_dx = math.cos(angle) * KNIFE_LENGTH
        tip_dy = math.sin(angle) * KNIFE_LENGTH
        # Перпендикуляр к направлению полёта - ширина клинка
        perp_dx = -math.sin(angle) * 3
        perp_dy = math.cos(angle) * 3

        points = [
            (screen_x + tip_dx, screen_y + tip_dy),
            (screen_x - tip_dx * 0.4 + perp_dx, screen_y - tip_dy * 0.4 + perp_dy),
            (screen_x - tip_dx * 0.4 - perp_dx, screen_y - tip_dy * 0.4 - perp_dy),
        ]
        pygame.draw.polygon(screen, KNIFE_COLOR, points)
        pygame.draw.polygon(screen, KNIFE_EDGE_COLOR, points, 1)
