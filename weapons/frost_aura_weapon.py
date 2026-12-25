import math
import random

import pygame

from settings import (
    ENEMY_HALF_SIZE_MARGIN,
    FROST_MAX_ZONES,
    FROST_MULTIPLIER_DAMAGE,
    FROST_MULTIPLIER_RADIUS,
    FROST_MULTIPLIER_ZONES,
    FROST_SLOW_DURATION,
    FROST_SLOW_FACTOR,
    FROST_SLOW_RADIUS,
    FROST_ZONE_DAMAGE,
    FROST_ZONE_ENEMY_TARGET_CHANCE,
    FROST_ZONE_LIFETIME,
    FROST_ZONE_RADIUS,
    FROST_ZONE_SPAWN_INTERVAL,
    FROST_ZONE_TICK,
    LIGHT_BLUE,
    WEAPON_FROST_AURA,
)
from systems.effect_manager import EffectManager
from weapons.weapon import Weapon, WeaponTypes


class FrostZone:
    """Микро-зона урона внутри поля позёмки: живёт недолго, бьёт тиками"""

    def __init__(self, x: float, y: float, now: int):
        self.x = x
        self.y = y
        self.born_time = now
        # Зона бьёт сразу при спавне: первый тик урона в том же кадре
        self.last_damage_time = now - FROST_ZONE_TICK - 1

    def expired(self, now: int) -> bool:
        return now - self.born_time > FROST_ZONE_LIFETIME

    def can_damage(self, now: int) -> bool:
        return now - self.last_damage_time > FROST_ZONE_TICK


class FrostAuraWeapon(Weapon):
    """Морозная позёмка: большое поле вокруг игрока замедляет врагов
    (статус SLOW), внутри поля вспыхивают микро-зоны, наносящие урон
    всем врагам в зоне.
    """

    WEAPON_TYPE = WeaponTypes.AURA

    def __init__(
        self,
        name=WEAPON_FROST_AURA,
        name_ui="Морозная позёмка",
        damage=FROST_ZONE_DAMAGE,
        cooldown=FROST_ZONE_TICK,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
    ):
        super().__init__(
            name=name,
            name_ui=name_ui,
            damage=damage,
            cooldown=cooldown,
            causes_bleeding_chance=causes_bleeding_chance,
            causes_burn_chance=causes_burn_chance,
            causes_poison_chance=causes_poison_chance,
        )
        self.slow_radius = FROST_SLOW_RADIUS
        self.slow_factor = FROST_SLOW_FACTOR
        self.slow_duration = FROST_SLOW_DURATION
        self.zone_radius = FROST_ZONE_RADIUS
        self.zone_lifetime = FROST_ZONE_LIFETIME
        self.zone_spawn_interval = FROST_ZONE_SPAWN_INTERVAL
        self.max_zones = FROST_MAX_ZONES
        self.zone_tick = FROST_ZONE_TICK
        self.enemy_target_chance = FROST_ZONE_ENEMY_TARGET_CHANCE
        self.zones: list[FrostZone] = []
        self.last_spawn_time = 0
        self.effect_manager = EffectManager()

    def max_zone_count(self) -> int:
        """Максимум зон с учётом уровней (+1 за чётный уровень)"""
        extra = (self.level // 2) * FROST_MULTIPLIER_ZONES
        return self.max_zones + extra

    def update(self, game):
        """Замедление врагов в поле и урон от зон"""
        player = self.owner
        now = pygame.time.get_ticks()

        self._apply_slow(game, player)
        self._spawn_zones(game, now, player)
        self._damage_zones(game, now)

    def _apply_slow(self, game, player):
        """Враги в поле замедляются: статус обновляется, пока внутри"""
        reach = self.slow_radius + ENEMY_HALF_SIZE_MARGIN
        grid = game.enemy_manager.spatial_grid
        for enemy in grid.query(
            player.rect.centerx, player.rect.centery, reach
        ):
            if not enemy.active:
                continue
            dx = enemy.rect.centerx - player.rect.centerx
            dy = enemy.rect.centery - player.rect.centery
            if dx * dx + dy * dy > self.slow_radius**2:
                continue
            enemy.apply_effect(
                self.effect_manager.create_slow_effect(
                    speed_factor=self.slow_factor,
                    duration=self.slow_duration,
                )
            )

    def _spawn_zones(self, game, now, player):
        """Периодический спавн зоны: с шансом на случайном враге в поле,
        иначе в случайной точке поля"""
        if len(self.zones) >= self.max_zone_count():
            return
        if now - self.last_spawn_time <= self.zone_spawn_interval:
            return
        self.last_spawn_time = now
        x, y = self._pick_zone_position(game, player)
        self.zones.append(FrostZone(x=x, y=y, now=now))

    def _pick_zone_position(self, game, player):
        """Позиция новой зоны: приоритет - случайный враг в поле"""
        if random.random() < self.enemy_target_chance:
            enemies = self._enemies_in_field(game, player)
            if enemies:
                enemy = random.choice(enemies)
                return enemy.rect.centerx, enemy.rect.centery
        angle = random.random() * 2 * math.pi
        radius = self.slow_radius * math.sqrt(random.random())
        return (
            player.rect.centerx + math.cos(angle) * radius,
            player.rect.centery + math.sin(angle) * radius,
        )

    def _enemies_in_field(self, game, player):
        """Живые враги внутри поля замедления (grid даёт кандидатов)"""
        reach = self.slow_radius + ENEMY_HALF_SIZE_MARGIN
        grid = game.enemy_manager.spatial_grid
        return [
            enemy
            for enemy in grid.query(
                player.rect.centerx, player.rect.centery, reach
            )
            if enemy.active
            and (enemy.rect.centerx - player.rect.centerx) ** 2
            + (enemy.rect.centery - player.rect.centery) ** 2
            <= self.slow_radius**2
        ]

    def _damage_zones(self, game, now):
        """Тик урона зон: враги в зоне идут в hit_enemies"""
        self.zones = [
            zone for zone in self.zones if not zone.expired(now)
        ]
        reach = self.zone_radius + ENEMY_HALF_SIZE_MARGIN
        grid = game.enemy_manager.spatial_grid
        for zone in self.zones:
            if not zone.can_damage(now):
                continue
            zone.last_damage_time = now
            for enemy in grid.query(zone.x, zone.y, reach):
                if not enemy.active:
                    continue
                dx = enemy.rect.centerx - zone.x
                dy = enemy.rect.centery - zone.y
                if dx * dx + dy * dy > self.zone_radius**2:
                    continue
                self.add_enemy_to_hit(enemy=enemy)

    def get_base_description(self) -> str:
        return (
            f"Замедляет врагов в радиусе {self.slow_radius} "
            f"(×{self.slow_factor}), урон {self.damage} в зонах"
        )

    def get_level_up_description(self) -> str:
        zones = self.max_zone_count()
        if (self.level + 1) % 2 == 0:
            zones += FROST_MULTIPLIER_ZONES
        return (
            f"Урон {self.damage + FROST_MULTIPLIER_DAMAGE}, "
            f"радиус {self.slow_radius + FROST_MULTIPLIER_RADIUS}, "
            f"зон {zones}"
        )

    def draw(self, screen, camera):
        """Поле замедления и зоны урона"""
        if not (self.owner and self.owner.active):
            return
        cx, cy = self.owner.rect.centerx, self.owner.rect.centery

        field_surface = pygame.Surface(
            (self.slow_radius * 2, self.slow_radius * 2), pygame.SRCALPHA
        )
        pygame.draw.circle(
            field_surface,
            (*LIGHT_BLUE, 60),
            (self.slow_radius, self.slow_radius),
            self.slow_radius,
        )
        screen.blit(
            field_surface,
            camera.apply_point(
                cx - self.slow_radius, cy - self.slow_radius
            ),
        )

        now = pygame.time.get_ticks()
        for zone in self.zones:
            pulse = 1 + 0.2 * math.sin(
                (now - zone.born_time) / FROST_ZONE_LIFETIME * math.pi
            )
            radius = int(self.zone_radius * pulse)
            zone_surface = pygame.Surface(
                (radius * 2, radius * 2), pygame.SRCALPHA
            )
            pygame.draw.circle(
                zone_surface,
                (*LIGHT_BLUE, 120),
                (radius, radius),
                radius,
            )
            screen.blit(
                zone_surface,
                camera.apply_point(zone.x - radius, zone.y - radius),
            )

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.slow_radius = int(self.slow_radius * multiplier)
        self.zone_radius = max(1, int(self.zone_radius * multiplier))

    def level_up(self):
        """Улучшение оружия"""
        self.level += 1
        self.damage += FROST_MULTIPLIER_DAMAGE
        self.slow_radius += FROST_MULTIPLIER_RADIUS
        return True
