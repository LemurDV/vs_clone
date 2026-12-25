import math

import pygame

from settings import (
    BLACK,
    ENEMY_HALF_SIZE_MARGIN,
    SCYTHE_MULTIPLIER_ANGLE,
    SCYTHE_MULTIPLIER_COOLDOWN,
    SCYTHE_MULTIPLIER_DAMAGE,
    SCYTHE_MULTIPLIER_RANGE,
    WEAPON_SCYTHE,
    YELLOW,
)
from weapons.weapon import Weapon, WeaponTypes


class ScytheWeapon(Weapon):
    def __init__(
        self,
        name: str = WEAPON_SCYTHE,
        name_ui: str = "Смертельная коса",
        damage: int = 6,
        cooldown: int = 1200,
        weapon_type=WeaponTypes.MELEE,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
        max_level: int = 6,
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

        self.attack_range = 80
        self.attack_angle = 60
        self.attack_duration = 300
        self.attack_start_time = 0
        self.is_attacking = False

        self.attack_direction = 0  # 0 = вправо

        # Для анимации (если захотим визуализировать без спрайта)
        self.attack_progress = 0  # 0..1

        self._cone_surface = None
        self._stats_surface = None
        self._rebuild_cached_surfaces()

    def update(self, game):
        """Обновление косы: анимация атаки и запуск новой атаки по кулдауну"""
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
        self.shoot(active_enemies=active_enemies, game=game)
        self.detect_enemies_in_range(
            enemies=candidates,
            direction=self.attack_direction,
        )

    def shoot(self, active_enemies, game):
        """Атака косой в направлении ближайшего врага"""
        if self.is_attacking:
            return

        # Находим ближайшего активного врага для определения направления
        if not active_enemies:
            return

        # Находим ближайшего врага
        nearest_enemy = min(
            active_enemies, key=lambda e: self.owner.distance_to(e)
        )

        # Вычисляем направление к ближайшему врагу
        dx = nearest_enemy.rect.centerx - self.owner.rect.centerx
        dy = nearest_enemy.rect.centery - self.owner.rect.centery

        # Сохраняем направление атаки (в радианах)
        self.attack_direction: float = math.atan2(dy, dx)

        # Запускаем атаку
        self.is_attacking = True
        self.attack_start_time = pygame.time.get_ticks()
        self.attack_progress = 0

    def detect_enemies_in_range(self, enemies, direction) -> None:
        """Возвращает врагов, находящихся в конусе атаки в заданном направлении"""
        player_pos = pygame.math.Vector2(self.owner.rect.center)

        # Преобразуем направление в вектор
        facing_vector = pygame.math.Vector2(
            math.cos(direction), math.sin(direction)
        )

        for enemy in enemies:
            if not enemy.active:
                continue

            enemy_pos = pygame.math.Vector2(enemy.rect.center)

            # Проверяем расстояние
            distance = player_pos.distance_to(enemy_pos)
            if distance > self.attack_range:
                continue

            # Проверяем угол
            if self.is_in_cone(player_pos, facing_vector, enemy_pos):
                self.add_enemy_to_hit(enemy=enemy)

    def is_in_cone(self, player_pos, facing_vector, enemy_pos):
        """Проверяет, находится ли точка в конусе"""
        to_enemy = enemy_pos - player_pos

        if to_enemy.length() == 0:
            return True

        to_enemy_normalized = to_enemy.normalize()

        # Вычисляем угол между направлением атаки и направлением к врагу
        dot_product = facing_vector.dot(to_enemy_normalized)

        # Защита от ошибок округления
        dot_product = max(-1, min(1, dot_product))

        angle_rad = math.acos(dot_product)
        angle_deg = math.degrees(angle_rad)

        # Проверяем, вписывается ли угол в половину угла конуса
        return angle_deg <= (self.attack_angle / 2)

    def draw(self, screen, camera):
        """Отрисовка области атаки (для дебага)"""
        if not self.is_attacking or not self.owner:
            return

        player_center = camera.apply_point(*self.owner.rect.center)

        # Только область атаки, без отрисовки косы
        self.draw_attack_cone(screen, player_center, self.attack_direction)

        # Простая индикация направления (если нужно)
        # self.draw_direction_indicator(
        #     screen, player_center, self.attack_direction
        # )

    def draw_attack_cone(self, screen, player_center, direction):
        # Кэшированный конус (нарисован направленным вправо), вращаем при отрисовке
        rotated = pygame.transform.rotate(
            self._cone_surface, -math.degrees(direction)
        )
        rect = rotated.get_rect(center=player_center)
        screen.blit(rotated, rect)
        screen.blit(
            self._stats_surface,
            (player_center[0] - 100, player_center[1] - 40),
        )

    def _rebuild_cached_surfaces(self):
        # Полупрозрачный конус, направленный вправо (angle = 0)
        size = self.attack_range * 2
        self._cone_surface = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (self.attack_range, self.attack_range)
        points = [center]
        for i in range(20):
            angle = math.radians(
                -self.attack_angle / 2 + (self.attack_angle * i / 20)
            )
            x = center[0] + math.cos(angle) * self.attack_range
            y = center[1] + math.sin(angle) * self.attack_range
            points.append((x, y))
        pygame.draw.polygon(self._cone_surface, (255, 255, 255, 100), points)

        # Текст с параметрами
        self._stats_surface = pygame.font.Font(None, 24).render(
            f"Range: {self.attack_range}  Angle: {self.attack_angle}°",
            True,
            BLACK,
        )

    def draw_direction_indicator(self, screen, player_center, direction):
        """Простая индикация направления атаки"""
        # Маленький круг на конце направления
        end_x = player_center[0] + math.cos(direction) * self.attack_range * 0.8
        end_y = player_center[1] + math.sin(direction) * self.attack_range * 0.8

        # Рисуем пульсирующий круг
        pulse_size = 5 + math.sin(pygame.time.get_ticks() * 0.01) * 2
        pygame.draw.circle(
            screen, YELLOW, (int(end_x), int(end_y)), int(pulse_size)
        )
        pygame.draw.circle(
            screen,
            (255, 100, 0),
            (int(end_x), int(end_y)),
            int(pulse_size * 0.6),
        )

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.attack_range = int(self.attack_range * multiplier)
        self._rebuild_cached_surfaces()

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage} по площади: конус {self.attack_angle}°, "
            f"радиус {self.attack_range}, откат {self.cooldown / 1000:.1f}с"
        )

    def get_level_up_description(self) -> str:
        parts = [
            f"Урон {self.damage + SCYTHE_MULTIPLIER_DAMAGE}",
            f"радиус {self.attack_range + SCYTHE_MULTIPLIER_RANGE} "
            f"(+{SCYTHE_MULTIPLIER_RANGE})",
            f"откат "
            f"{max(700, self.cooldown - SCYTHE_MULTIPLIER_COOLDOWN) / 1000:.1f}с",
        ]
        if (self.level + 1) % 2 == 0:
            parts.append(f"конус +{SCYTHE_MULTIPLIER_ANGLE}°")
        return ", ".join(parts)

    def level_up(self):
        """Улучшение косы"""
        if self.level == self.max_level:
            return False

        self.level += 1
        self.damage += SCYTHE_MULTIPLIER_DAMAGE
        self.cooldown = max(700, self.cooldown - SCYTHE_MULTIPLIER_COOLDOWN)
        self.attack_range += SCYTHE_MULTIPLIER_RANGE

        if self.level % 2 == 0:
            if self.attack_angle + SCYTHE_MULTIPLIER_ANGLE > 360:
                self.attack_angle = 360
            else:
                self.attack_angle = min(
                    360, self.attack_angle + SCYTHE_MULTIPLIER_ANGLE
                )

        self._rebuild_cached_surfaces()
        return True

    @property
    def is_weapon(self):
        return True
