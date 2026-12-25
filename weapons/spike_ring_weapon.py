import math

import pygame

from settings import (
    ENEMY_HALF_SIZE_MARGIN,
    ORANGE,
    SPIKE_RING_HIT_INTERVAL,
    SPIKE_RING_MULTIPLIER_DAMAGE,
    SPIKE_RING_MULTIPLIER_RADIUS,
    SPIKE_RING_MULTIPLIER_SPIKES,
    SPIKE_RING_ORBIT_RADIUS,
    SPIKE_RING_ROTATION_PERIOD,
    SPIKE_RING_SPIKE_RADIUS,
    SPIKE_RING_SPIKES,
    WEAPON_SPIKE_RING,
)
from weapons.weapon import Weapon, WeaponTypes


class SpikeRingWeapon(Weapon):
    """Шипастое кольцо: шипы крутятся по орбите вокруг игрока и бьют
    врагов при контакте. Повторный удар по врагу не чаще hit_interval.
    """

    WEAPON_TYPE = WeaponTypes.AURA

    def __init__(
        self,
        name=WEAPON_SPIKE_RING,
        name_ui="Шипастое кольцо",
        damage=4,
        cooldown=SPIKE_RING_HIT_INTERVAL,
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
        self.spike_count = SPIKE_RING_SPIKES
        self.orbit_radius = SPIKE_RING_ORBIT_RADIUS
        self.spike_radius = SPIKE_RING_SPIKE_RADIUS
        self.rotation_period = SPIKE_RING_ROTATION_PERIOD
        self.hit_interval = SPIKE_RING_HIT_INTERVAL
        # Пер-враговые ворота урона: {enemy: время последнего удара}
        self.last_hit_times: dict = {}

    def spike_positions(self, player) -> list[tuple[float, float]]:
        """Текущие позиции шипов по орбите вокруг игрока.

        Пассивка «боезапас» (поножи) добавляет шипы.
        """
        now = pygame.time.get_ticks()
        base_angle = (now % self.rotation_period) / self.rotation_period * (
            2 * math.pi
        )
        count = self.spike_count + self.projectile_bonus()
        step = 2 * math.pi / count
        cx, cy = player.rect.centerx, player.rect.centery
        return [
            (
                cx + math.cos(base_angle + i * step) * self.orbit_radius,
                cy + math.sin(base_angle + i * step) * self.orbit_radius,
            )
            for i in range(count)
        ]

    def update(self, game):
        """Контакт шипов с врагами: ворота урона на каждого врага"""
        player = self.owner
        now = pygame.time.get_ticks()
        self._prune_gates(now)

        positions = self.spike_positions(player)
        reach = self.spike_radius + ENEMY_HALF_SIZE_MARGIN
        grid = game.enemy_manager.spatial_grid

        for x, y in positions:
            for enemy in grid.query(x, y, reach):
                if not enemy.active:
                    continue
                dx = enemy.rect.centerx - x
                dy = enemy.rect.centery - y
                if dx * dx + dy * dy > reach * reach:
                    continue
                last_hit = self.last_hit_times.get(enemy, -10**9)
                if now - last_hit < self.hit_interval:
                    continue
                self.last_hit_times[enemy] = now
                self.add_enemy_to_hit(enemy=enemy)

    def _prune_gates(self, now):
        """Уборка ворот умерших врагов, чтобы словарь не рос вечно"""
        if len(self.last_hit_times) < 200:
            return
        self.last_hit_times = {
            enemy: time
            for enemy, time in self.last_hit_times.items()
            if enemy.active and now - time < 5000
        }

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage} шипами по орбите {self.orbit_radius}, "
            f"шипов {self.spike_count}"
        )

    def get_level_up_description(self) -> str:
        spikes = (
            self.spike_count + SPIKE_RING_MULTIPLIER_SPIKES
        )
        radius = self.orbit_radius
        if (self.level + 1) % 2 == 0:
            radius += SPIKE_RING_MULTIPLIER_RADIUS
        return (
            f"Урон {self.damage + SPIKE_RING_MULTIPLIER_DAMAGE}, "
            f"шипов {spikes}, орбита {radius}"
        )

    def draw(self, screen, camera):
        """Отрисовка шипов на орбите"""
        if not (self.owner and self.owner.active):
            return
        for x, y in self.spike_positions(self.owner):
            sx, sy = camera.apply_point(x, y)
            pygame.draw.circle(
                screen, ORANGE, (int(sx), int(sy)), self.spike_radius
            )

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.orbit_radius = int(self.orbit_radius * multiplier)
        self.spike_radius = max(1, int(self.spike_radius * multiplier))

    def level_up(self):
        """Улучшение оружия"""
        self.level += 1
        self.damage += SPIKE_RING_MULTIPLIER_DAMAGE
        self.spike_count += SPIKE_RING_MULTIPLIER_SPIKES
        if self.level % 2 == 0:
            self.orbit_radius += SPIKE_RING_MULTIPLIER_RADIUS
        return True
