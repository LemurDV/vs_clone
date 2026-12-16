import math

from loguru import logger
import pygame

from settings import (
    ENEMY_HALF_SIZE_MARGIN,
    LASER_BEAM,
    WEAPON_LASER_BEAM,
)
from weapons.weapon import Weapon, WeaponTypes


class LaserBeamWeapon(Weapon):
    def __init__(
        self,
        name=WEAPON_LASER_BEAM,
        name_ui="Лазерный луч",
        damage=3,
        cooldown=2200,
        weapon_type=WeaponTypes.BEAM,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
        max_level: int = 10,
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

        self.beam_length = 75
        self.beam_width = 6
        self.beam_duration = 3000
        self.beam_start_time = 0
        self.is_firing = False

        self.current_angle = 0

        self.beam_count = 1

        self.beam_color = LASER_BEAM
        self.beam_opacity = 255

        self.active_beams = []

        self.last_damage_time = {}
        self.damage_interval = 500  # Урон раз в 0.5 секунды

        self._beam_surface = None
        self._rebuild_beam_surface()

    def _rebuild_beam_surface(self):
        # Горизонтальный луч с кругом на конце; при отрисовке вращаем и задаём альфу
        self._beam_surface = pygame.Surface(
            (self.beam_length, self.beam_width), pygame.SRCALPHA
        )
        pygame.draw.line(
            self._beam_surface,
            self.beam_color,
            (0, self.beam_width // 2),
            (self.beam_length, self.beam_width // 2),
            self.beam_width,
        )
        pygame.draw.circle(
            self._beam_surface,
            self.beam_color,
            (self.beam_length - self.beam_width // 2, self.beam_width // 2),
            self.beam_width // 2,
        )

    def update(self, game):
        current_time = pygame.time.get_ticks()

        if not self.is_firing:
            if self.can_attack():
                self.action_after_deal_damage()
                self.shoot(game)
            return

        elapsed = current_time - self.beam_start_time

        if elapsed < self.beam_duration:
            self.current_angle = (elapsed / self.beam_duration) * 2 * math.pi

            # Плавное появление и исчезание
            progress = elapsed / self.beam_duration
            if progress < 0.2:  # Появление
                self.beam_opacity = int(255 * (progress / 0.2))
            elif progress > 0.8:  # Исчезание
                self.beam_opacity = int(255 * (1 - (progress - 0.8) / 0.2))
            else:
                self.beam_opacity = 255

            # Обновляем позиции лучей
            self._update_beam_positions(game)

            # Проверяем попадания и наносим урон
            self._check_collisions_and_damage(game, current_time)
        else:
            # Луч исчез
            self.is_firing = False
            self.active_beams.clear()
            self.last_damage_time.clear()
            self.beam_opacity = 255

    def shoot(self, game):
        if self.is_firing:
            return

        player_center = self.owner.rect.center
        self.active_beams.clear()
        self.last_damage_time.clear()

        self._create_beams(player_center)

        self.is_firing = True
        self.beam_start_time = pygame.time.get_ticks()
        self.current_angle = 0
        self.beam_opacity = 255

        self._update_beam_positions(game)

        beam_word = "лучей" if self.beam_count > 1 else "луч"
        logger.debug(f"Лазер активирован: {self.beam_count} {beam_word}")

    def _create_beams(self, player_center):
        self.active_beams.clear()

        # Бонусные снаряды владельца (поножи) добавляют лучи
        total_beams = self.beam_count + self.projectile_bonus()
        for i in range(total_beams):
            # Равномерно распределяем лучи по кругу
            angle_offset = (i / total_beams) * 2 * math.pi

            self.active_beams.append(
                {
                    "start": player_center,
                    "end": player_center,
                    "angle_offset": angle_offset,
                    "length": self.beam_length,
                    "width": self.beam_width,
                    "color": self.beam_color,
                }
            )

    def _update_beam_positions(self, game):
        player_center = self.owner.rect.center

        for beam in self.active_beams:
            # Вычисляем полный угол для этого луча
            total_angle = self.current_angle + beam["angle_offset"]

            # Вычисляем конечную точку
            end_x = player_center[0] + math.cos(total_angle) * beam["length"]
            end_y = player_center[1] + math.sin(total_angle) * beam["length"]

            # Обновляем позиции
            beam["start"] = player_center
            beam["end"] = (end_x, end_y)
            beam["direction"] = total_angle

    def _check_collisions_and_damage(self, game, current_time):
        player_center = self.owner.rect.center
        candidates = game.enemy_manager.spatial_grid.query(
            player_center[0],
            player_center[1],
            self.beam_length + ENEMY_HALF_SIZE_MARGIN,
        )

        if not candidates:
            return

        enemies_in_beam_now = set()

        for beam in self.active_beams:
            enemies_hit = self._get_enemies_in_beam(
                candidates,
                beam["start"],
                beam["end"],
                beam["direction"],
                beam["width"],
            )

            enemies_in_beam_now.update(enemies_hit)

        for enemy in enemies_in_beam_now:
            last_damage = self.last_damage_time.get(enemy, 0)

            if current_time - last_damage >= self.damage_interval:
                self.add_enemy_to_hit(enemy)
                self.last_damage_time[enemy] = current_time

    def _get_enemies_in_beam(
        self, enemies, start_pos, end_pos, direction, beam_width
    ):
        enemies_hit = []

        # Проверяем, что луч имеет ненулевую длину
        dx = end_pos[0] - start_pos[0]
        dy = end_pos[1] - start_pos[1]
        beam_length_sq = dx * dx + dy * dy

        if beam_length_sq < 1:
            return enemies_hit

        # Нормализуем направление
        inv_length = 1.0 / math.sqrt(beam_length_sq)
        nx = dx * inv_length
        ny = dy * inv_length
        beam_length = math.sqrt(beam_length_sq)

        for enemy in enemies:
            if not enemy.active:
                continue

            # Вектор от начала луча до врага
            ex = enemy.rect.centerx - start_pos[0]
            ey = enemy.rect.centery - start_pos[1]

            # Проекция на луч
            projection = ex * nx + ey * ny

            if projection < 0 or projection > beam_length:
                continue

            # Ближайшая точка на луче
            closest_x = start_pos[0] + nx * projection
            closest_y = start_pos[1] + ny * projection

            # Расстояние до луча
            dist_sq = (enemy.rect.centerx - closest_x) ** 2 + (
                enemy.rect.centery - closest_y
            ) ** 2
            enemy_radius = enemy.rect.width / 2

            if dist_sq <= (enemy_radius + beam_width) ** 2:
                enemies_hit.append(enemy)

        return enemies_hit

    def draw(self, screen, camera):
        if not self.is_firing or not self.owner or not self.active_beams:
            return

        for beam in self.active_beams:
            if "end" in beam and beam["end"] != beam["start"]:
                self._draw_beam(
                    screen,
                    beam["start"],
                    beam["end"],
                    beam["color"],
                    camera,
                )

    def _draw_beam(self, screen, start_pos, end_pos, color, camera):
        rotated = pygame.transform.rotate(
            self._beam_surface,
            -math.degrees(
                math.atan2(end_pos[1] - start_pos[1], end_pos[0] - start_pos[0])
            ),
        )
        rotated.set_alpha(self.beam_opacity)

        midpoint = (
            (start_pos[0] + end_pos[0]) / 2,
            (start_pos[1] + end_pos[1]) / 2,
        )
        rect = rotated.get_rect(center=camera.apply_point(*midpoint))
        screen.blit(rotated, rect)

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.beam_length = int(self.beam_length * multiplier)
        self.beam_width = max(1, int(self.beam_width * multiplier))
        self._rebuild_beam_surface()

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage}, {self.beam_count} вращающийся луч "
            f"длиной {self.beam_length}, урон раз в 0.5с"
        )

    def get_level_up_description(self) -> str:
        new_level = self.level + 1
        parts = [f"Урон {self.damage + 1}"]
        if new_level == 5 or new_level == 10:
            parts.append(f"лучей {self.beam_count + 1}")
        if new_level % 3 == 0:
            parts.append(f"толщина {self.beam_width + 1}")
        parts.append(f"длина {self.beam_length + 1}")
        parts.append(f"откат {max(1800, self.cooldown - 30)} мс")
        return ", ".join(parts)

    def level_up(self):
        if self.level == self.max_level:
            return False

        self.level += 1

        self.damage += 1
        self.cooldown = max(1800, self.cooldown - 30)
        self.beam_length += 1

        if self.level % 3 == 0:
            self.beam_width += 1

        self._rebuild_beam_surface()

        if self.level == 5:
            self.beam_count += 1
        elif self.level == 10:
            self.beam_count += 1

        return True

    @property
    def is_weapon(self):
        return True
