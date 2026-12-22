import math

import pygame

from settings import (
    AXE_INNER_RANGE,
    AXE_MULTIPLIER_COOLDOWN,
    AXE_MULTIPLIER_DAMAGE,
    AXE_MULTIPLIER_RANGE,
    BLACK,
    ENEMY_HALF_SIZE_MARGIN,
    WEAPON_AXE,
    YELLOW,
)
from weapons.weapon import Weapon, WeaponTypes


class AxeWeapon(Weapon):
    """Топор: замах широким кольцевым сектором в сторону ближайшего врага.
    Вблизи владельца урона нет - там рукоятка (мёртвая зона)"""

    def __init__(
        self,
        name: str = WEAPON_AXE,
        name_ui: str = "Топор",
        damage: int = 7,
        cooldown: int = 1800,
        weapon_type=WeaponTypes.MELEE,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
        max_level: int = 5,
    ):
        super().__init__(
            name=name,
            name_ui=name_ui,
            damage=damage,
            cooldown=cooldown,
            weapon_type=weapon_type,
            causes_bleeding_chance=causes_bleeding_chance,
            causes_burn_chance=causes_burn_chance,
            causes_poison_chance=causes_poison_chance,
            max_level=max_level,
        )

        self.attack_range = 110
        self.attack_min_range = AXE_INNER_RANGE
        self.attack_angle = 120
        self.attack_duration = 350
        self.attack_start_time = 0
        self.is_attacking = False

        self.attack_direction = 0  # 0 = вправо

        # Для анимации (если захотим визуализировать без спрайта)
        self.attack_progress = 0  # 0..1

        self._sector_surface = None
        self._stats_surface = None
        self._rebuild_cached_surfaces()

    def update(self, game):
        """Обновление топора: анимация атаки и запуск новой атаки по кулдауну"""
        current_time = pygame.time.get_ticks()

        if self.is_attacking:
            self.attack_progress = min(
                1.0,
                (current_time - self.attack_start_time) / self.attack_duration,
            )

            if current_time - self.attack_start_time > self.attack_duration:
                self.is_attacking = False
                self.attack_progress = 0
            return

        if not self.can_attack():
            return
        self.action_after_deal_damage()

        player = self.owner
        grid = game.enemy_manager.spatial_grid
        candidates = grid.query(
            player.rect.centerx,
            player.rect.centery,
            self.attack_range + ENEMY_HALF_SIZE_MARGIN,
        )
        if not candidates:
            return

        active_enemies = game.enemy_manager.active_enemies
        self.shoot(active_enemies=active_enemies)
        self.detect_enemies_in_range(
            enemies=candidates,
            direction=self.attack_direction,
        )

    def shoot(self, active_enemies):
        """Замах топором в направлении ближайшего врага"""
        if self.is_attacking:
            return

        if not active_enemies:
            return

        nearest_enemy = min(
            active_enemies, key=lambda e: self.owner.distance_to(e)
        )

        dx = nearest_enemy.rect.centerx - self.owner.rect.centerx
        dy = nearest_enemy.rect.centery - self.owner.rect.centery

        self.attack_direction: float = math.atan2(dy, dx)

        self.is_attacking = True
        self.attack_start_time = pygame.time.get_ticks()
        self.attack_progress = 0

    def detect_enemies_in_range(self, enemies, direction) -> None:
        """Враги в кольцевом секторе атаки: за мёртвой зоной, до радиуса,
        в пределах угла вокруг направления атаки"""
        player_pos = pygame.math.Vector2(self.owner.rect.center)

        facing_vector = pygame.math.Vector2(
            math.cos(direction), math.sin(direction)
        )

        for enemy in enemies:
            if not enemy.active:
                continue

            enemy_pos = pygame.math.Vector2(enemy.rect.center)

            distance = player_pos.distance_to(enemy_pos)
            if distance <= self.attack_min_range:
                continue
            if distance > self.attack_range:
                continue

            if self.is_in_sector(player_pos, facing_vector, enemy_pos):
                self.add_enemy_to_hit(enemy=enemy)

    def is_in_sector(self, player_pos, facing_vector, enemy_pos):
        """Проверяет, находится ли точка в секторе (вне мёртвой зоны)"""
        to_enemy = enemy_pos - player_pos

        if to_enemy.length() == 0:
            return False

        to_enemy_normalized = to_enemy.normalize()

        dot_product = facing_vector.dot(to_enemy_normalized)

        # Защита от ошибок округления
        dot_product = max(-1, min(1, dot_product))

        angle_rad = math.acos(dot_product)
        angle_deg = math.degrees(angle_rad)

        return angle_deg <= (self.attack_angle / 2)

    def draw(self, screen, camera):
        """Отрисовка области атаки (для дебага)"""
        if not self.is_attacking or not self.owner:
            return

        player_center = camera.apply_point(*self.owner.rect.center)

        self.draw_attack_sector(screen, player_center, self.attack_direction)

    def draw_attack_sector(self, screen, player_center, direction):
        # Кэшированный сектор (нарисован направленным вправо), вращаем при отрисовке
        rotated = pygame.transform.rotate(
            self._sector_surface, -math.degrees(direction)
        )
        rect = rotated.get_rect(center=player_center)
        screen.blit(rotated, rect)
        screen.blit(
            self._stats_surface,
            (player_center[0] - 100, player_center[1] - 40),
        )

    def _rebuild_cached_surfaces(self):
        # Полупрозрачное кольцо-сектор, направленный вправо (angle = 0)
        size = self.attack_range * 2
        self._sector_surface = pygame.Surface(
            (size, size), pygame.SRCALPHA
        )
        center = (self.attack_range, self.attack_range)

        points = []
        # Внешняя дуга по ходу угла
        for i in range(20):
            angle = math.radians(
                -self.attack_angle / 2 + (self.attack_angle * i / 20)
            )
            x = center[0] + math.cos(angle) * self.attack_range
            y = center[1] + math.sin(angle) * self.attack_range
            points.append((x, y))
        # Внутренняя дуга обратно (мёртвая зона)
        for i in range(20):
            angle = math.radians(
                self.attack_angle / 2 - (self.attack_angle * i / 20)
            )
            x = center[0] + math.cos(angle) * self.attack_min_range
            y = center[1] + math.sin(angle) * self.attack_min_range
            points.append((x, y))
        pygame.draw.polygon(self._sector_surface, (255, 255, 255, 100), points)

        # Текст с параметрами
        self._stats_surface = pygame.font.Font(None, 24).render(
            f"Range: {self.attack_range}  Dead: {self.attack_min_range}  "
            f"Angle: {self.attack_angle}°",
            True,
            BLACK,
        )

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.attack_range = int(self.attack_range * multiplier)
        self._rebuild_cached_surfaces()

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage} по площади, топор бьёт сектором "
            f"{self.attack_angle}° с мёртвой зоной {self.attack_min_range} "
            f"(радиус {self.attack_range}), откат {self.cooldown / 1000:.1f}с"
        )

    def get_level_up_description(self) -> str:
        parts = [
            f"Урон {self.damage + AXE_MULTIPLIER_DAMAGE}",
            f"радиус {self.attack_range + AXE_MULTIPLIER_RANGE} "
            f"(+{AXE_MULTIPLIER_RANGE})",
            f"откат "
            f"{max(1200, self.cooldown - AXE_MULTIPLIER_COOLDOWN) / 1000:.1f}с",
        ]
        return ", ".join(parts)

    def level_up(self):
        """Улучшение топора"""
        if self.level == self.max_level:
            return False

        self.level += 1
        self.damage += AXE_MULTIPLIER_DAMAGE
        self.cooldown = max(1200, self.cooldown - AXE_MULTIPLIER_COOLDOWN)
        self.attack_range += AXE_MULTIPLIER_RANGE

        self._rebuild_cached_surfaces()
        return True

    @property
    def is_weapon(self):
        return True
