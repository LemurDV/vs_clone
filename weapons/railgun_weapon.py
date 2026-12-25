import math

import pygame

from settings import (
    LASER_BEAM,
    RAILGUN_BEAM_DURATION,
    RAILGUN_BEAM_LENGTH,
    RAILGUN_BEAM_WIDTH,
    RAILGUN_MAX_LEVEL,
    RAILGUN_MULTIPLIER_DAMAGE,
    RAILGUN_MULTIPLIER_WIDTH,
    WEAPON_RAILGUN,
)
from weapons.weapon import Weapon, WeaponTypes


class RailgunWeapon(Weapon):
    """Рельсотрон: мгновенный пробивающий луч в сторону ближайшего
    врага, урон получают все враги на линии. На последнем уровне -
    два луча (в первого и второго ближайших врагов).
    """

    WEAPON_TYPE = WeaponTypes.BEAM

    def __init__(
        self,
        name=WEAPON_RAILGUN,
        name_ui="Рельсотрон",
        damage=12,
        cooldown=2500,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
        max_level=RAILGUN_MAX_LEVEL,
    ):
        super().__init__(
            name=name,
            name_ui=name_ui,
            damage=damage,
            cooldown=cooldown,
            causes_bleeding_chance=causes_bleeding_chance,
            causes_burn_chance=causes_burn_chance,
            causes_poison_chance=causes_poison_chance,
            max_level=max_level,
        )
        self.beam_length = RAILGUN_BEAM_LENGTH
        self.beam_width = RAILGUN_BEAM_WIDTH
        self.beam_duration = RAILGUN_BEAM_DURATION
        # Вспышки выстрелов для отрисовки: [(угол, время выстрела)]
        self.active_beams: list[tuple[float, int]] = []

    def beam_count(self) -> int:
        """Лучей в залпе: второй появляется на последнем уровне"""
        return 2 if self.level >= self.max_level else 1

    def update(self, game):
        """По кулдауну выстрел лучами в ближайших врагов"""
        if not self.can_attack():
            self._fade_beams()
            return
        self.action_after_deal_damage()
        self._fade_beams()

        now = pygame.time.get_ticks()
        targets = self._nearest_enemies(game, self.beam_count())
        if not targets:
            return

        for enemy in targets:
            angle = math.atan2(
                enemy.rect.centery - self.owner.rect.centery,
                enemy.rect.centerx - self.owner.rect.centerx,
            )
            self.active_beams.append((angle, now))
            for hit in self._enemies_on_line(
                angle, game.enemy_manager.active_enemies
            ):
                self.add_enemy_to_hit(enemy=hit)

    def _nearest_enemies(self, game, count: int) -> list:
        """Ближайшие живые враги (до count штук)"""
        player = self.owner
        active = [
            enemy
            for enemy in game.enemy_manager.active_enemies
            if enemy.active
        ]
        active.sort(key=lambda e: player.distance_to(e))
        return active[:count]

    def _enemies_on_line(self, angle: float, enemies) -> list:
        """Все враги на линии луча от игрока (толщина = ширина луча)"""
        player = self.owner
        cx, cy = player.rect.centerx, player.rect.centery
        dx = math.cos(angle)
        dy = math.sin(angle)
        reach = self.beam_width

        hits = []
        for enemy in enemies:
            if not enemy.active:
                continue
            ex = enemy.rect.centerx - cx
            ey = enemy.rect.centery - cy
            projection = ex * dx + ey * dy
            if projection < 0 or projection > self.beam_length:
                continue
            closest_x = dx * projection
            closest_y = dy * projection
            dist_sq = (ex - closest_x) ** 2 + (ey - closest_y) ** 2
            enemy_radius = enemy.rect.width / 2
            if dist_sq <= (enemy_radius + reach) ** 2:
                hits.append(enemy)
        return hits

    def _fade_beams(self):
        """Уборка отгоревших вспышек"""
        now = pygame.time.get_ticks()
        self.active_beams = [
            beam
            for beam in self.active_beams
            if now - beam[1] <= self.beam_duration
        ]

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage} лучом {self.beam_length} пкс, "
            f"пробивает всех на линии"
        )

    def get_level_up_description(self) -> str:
        width = self.beam_width
        if (self.level + 1) % 3 == 0:
            width += RAILGUN_MULTIPLIER_WIDTH
        return (
            f"Урон {self.damage + RAILGUN_MULTIPLIER_DAMAGE}, "
            f"ширина {width}"
        )

    def draw(self, screen, camera):
        """Вспышки лучей: вспыхивают и гаснут за beam_duration"""
        if not (self.owner and self.owner.active):
            return
        now = pygame.time.get_ticks()
        for angle, fired_at in self.active_beams:
            progress = (now - fired_at) / self.beam_duration
            if progress > 1:
                continue
            alpha = int(255 * (1 - progress))
            self._draw_beam(screen, camera, angle, alpha)

    def _draw_beam(self, screen, camera, angle: float, alpha: int):
        cx, cy = self.owner.rect.centerx, self.owner.rect.centery
        length = self.beam_length
        width = max(1, int(self.beam_width * (1 - 0.5 * alpha / 255)))
        offset_x = math.cos(angle) * length
        offset_y = math.sin(angle) * length
        start = camera.apply_point(cx, cy)
        end = camera.apply_point(cx + offset_x, cy + offset_y)

        # Полупрозрачный луч: поверхность по габаритам линии на экране
        min_x = int(min(start[0], end[0])) - width
        min_y = int(min(start[1], end[1])) - width
        box_w = int(abs(end[0] - start[0])) + width * 2
        box_h = int(abs(end[1] - start[1])) + width * 2
        if box_w < 1 or box_h < 1:
            return
        beam_surface = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        local_start = (int(start[0]) - min_x, int(start[1]) - min_y)
        local_end = (int(end[0]) - min_x, int(end[1]) - min_y)
        pygame.draw.line(
            beam_surface, (*LASER_BEAM, alpha), local_start, local_end, width
        )
        screen.blit(beam_surface, (min_x, min_y))

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.beam_width = max(1, int(self.beam_width * multiplier))

    def level_up(self):
        """Улучшение оружия"""
        self.level += 1
        self.damage += RAILGUN_MULTIPLIER_DAMAGE
        if self.level % 3 == 0:
            self.beam_width += RAILGUN_MULTIPLIER_WIDTH
        return True
