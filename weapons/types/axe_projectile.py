import math

import pygame

from settings import ENEMY_HALF_SIZE_MARGIN


AXE_RADIUS = 14
AXE_COLOR = (192, 192, 192)
HANDLE_COLOR = (139, 90, 43)


class AxeProjectile:
    """Метательный топор-бумеранг: летит вперёд, пробивая врагов,
    затем возвращается к хозяину и бьёт ещё раз."""

    OUTWARD = 0
    RETURNING = 1

    def __init__(
        self, x, y, target_x, target_y, speed, max_distance, radius=AXE_RADIUS
    ):
        self.x = x
        self.y = y
        self.radius = radius
        direction_x = target_x - x
        direction_y = target_y - y
        distance = max(0.1, math.hypot(direction_x, direction_y))
        self.velocity_x = direction_x / distance * speed
        self.velocity_y = direction_y / distance * speed
        self.speed = speed
        self.max_distance = max_distance
        self.distance_traveled = 0.0
        self.state = self.OUTWARD
        self.rotation_angle = 0.0
        self.hit_enemies = set()

    def update_position(self, owner_center):
        self.rotation_angle += 0.35
        if self.state == self.OUTWARD:
            self.x += self.velocity_x
            self.y += self.velocity_y
            self.distance_traveled += self.speed
            if self.distance_traveled >= self.max_distance:
                self.state = self.RETURNING
                self.hit_enemies.clear()  # на обратном пути бьёт заново
        else:
            dx = owner_center[0] - self.x
            dy = owner_center[1] - self.y
            distance = max(0.1, math.hypot(dx, dy))
            self.x += dx / distance * self.speed
            self.y += dy / distance * self.speed

    def find_hits(self, grid) -> list:
        """Враги, которых топор задел в этом кадре (без повторов)"""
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

    def has_returned(self, owner_center) -> bool:
        if self.state == self.RETURNING:
            return (
                math.hypot(owner_center[0] - self.x, owner_center[1] - self.y)
                < 20
            )
        return False

    def draw(self, screen, camera):
        center = camera.apply_point(self.x, self.y)
        handle_dx = math.cos(self.rotation_angle) * self.radius * 0.85
        handle_dy = math.sin(self.rotation_angle) * self.radius * 0.85
        # Рукоять
        pygame.draw.line(
            screen,
            HANDLE_COLOR,
            (int(center[0] - handle_dx), int(center[1] - handle_dy)),
            (int(center[0] + handle_dx), int(center[1] + handle_dy)),
            3,
        )
        # Лезвие
        pygame.draw.circle(screen, AXE_COLOR, center, int(self.radius * 0.6))
