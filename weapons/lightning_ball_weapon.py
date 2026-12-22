import math
import random

import pygame

from settings import (
    ENEMY_HALF_SIZE_MARGIN,
    LIGHT_BLUE,
    LIGHTNING_BALL_AOE_RADIUS,
    LIGHTNING_BALL_MULTIPLIER_AOE,
    LIGHTNING_BALL_MULTIPLIER_COOLDOWN,
    LIGHTNING_BALL_MULTIPLIER_DAMAGE,
    LIGHTNING_BALL_PULSE_INTERVAL,
    WEAPON_LIGHTNING_BALL,
)
from weapons.types.lightning_ball_projectile import LightningBallProjectile
from weapons.weapon import Weapon, WeaponTypes


class LightningBallWeapon(Weapon):
    """Шары молний летят по прямой в случайном направлении, не гаснут
    об врагов; каждый шар периодически бьёт всех врагов рядом (пульс)"""

    def __init__(
        self,
        name=WEAPON_LIGHTNING_BALL,
        name_ui="Шар молний",
        damage=2,
        cooldown=800,
        weapon_type=WeaponTypes.PROJECTILE,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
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
        )
        self.projectiles = []
        self.lightning_effects = []
        self.max_projectiles = 1
        self.ball_speed: float = 3.0
        self.max_distance = 300
        self.aoe_radius = LIGHTNING_BALL_AOE_RADIUS
        self.pulse_interval = LIGHTNING_BALL_PULSE_INTERVAL

    def update(self, game):
        """По кулдауну стреляем, каждый кадр двигаем шары и пульсируем"""
        if self.can_attack():
            self.action_after_deal_damage()
            self.shoot()

        current_time = pygame.time.get_ticks()
        for ball in self.projectiles[:]:
            ball.update_position()

            if not ball.active:
                self.projectiles.remove(ball)
                continue

            if current_time - ball.last_pulse_at < self.pulse_interval:
                continue
            ball.last_pulse_at = current_time
            self.pulse_damage(ball, game)

    def pulse_damage(self, ball, game):
        """Пульс шара: урон всем активным врагам в радиусе, дуга молнии
        от шара к каждому задетому"""
        candidates = game.enemy_manager.spatial_grid.query(
            ball.x, ball.y, self.aoe_radius + ENEMY_HALF_SIZE_MARGIN
        )
        for enemy in candidates:
            if not enemy.active:
                continue
            if (
                math.hypot(
                    enemy.rect.centerx - ball.x, enemy.rect.centery - ball.y
                )
                > self.aoe_radius + enemy.radius
            ):
                continue
            self.add_enemy_to_hit(enemy)
            self.create_lightning_effect(ball, enemy)

    def create_lightning_effect(self, ball, target):
        """Визуальный эффект молнии от шара к задетому врагу"""
        self.lightning_effects.append(
            {
                "start_pos": (ball.x, ball.y),
                "end_pos": (target.rect.centerx, target.rect.centery),
                "lifetime": 3,  # кадров
                "width": 3,
            }
        )

    def shoot(self):
        """Выстрел шарами молний в случайных направлениях"""
        # Сколько шаров можем выпустить
        balls_to_shoot = (
            self.max_projectiles + self.projectile_bonus()
            - len(self.projectiles)
        )

        for _ in range(max(0, balls_to_shoot)):
            angle = random.uniform(0, math.tau)
            ball = LightningBallProjectile(
                self.owner.rect.centerx,
                self.owner.rect.centery,
                angle,
                self.get_damage(),
                self.ball_speed,
                self.max_distance,
            )
            ball.radius = int(ball.radius * self.size_multiplier)
            self.projectiles.append(ball)

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        for ball in self.projectiles:
            ball.radius = int(ball.radius * multiplier)

    def draw(self, screen, camera):
        """Отрисовка шаров и эффектов молний"""
        for ball in self.projectiles:
            ball.draw(screen, camera)

        # Отрисовываем эффекты молний
        for effect in self.lightning_effects[:]:
            start_pos = camera.apply_point(*effect["start_pos"])
            end_pos = camera.apply_point(*effect["end_pos"])
            # Молния
            pygame.draw.line(
                screen,
                LIGHT_BLUE,
                start_pos,
                end_pos,
                effect["width"],
            )
            # Свечение (более тонкая белая линия)
            pygame.draw.line(
                screen,
                (255, 255, 255),
                start_pos,
                end_pos,
                max(1, effect["width"] - 2),
            )

            effect["lifetime"] -= 1
            if effect["lifetime"] <= 0:
                self.lightning_effects.remove(effect)

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage}, {self.max_projectiles} шара: летит по "
            f"прямой, радиус пульса {self.aoe_radius}, бьёт всех рядом "
            f"каждые {self.pulse_interval / 1000:.1f}с, откат "
            f"{self.cooldown / 1000:.1f}с"
        )

    def get_level_up_description(self) -> str:
        parts = [f"Урон {self.damage + LIGHTNING_BALL_MULTIPLIER_DAMAGE}"]
        if (self.level + 1) % 2 == 0:
            parts.append(
                f"радиус пульса {self.aoe_radius + LIGHTNING_BALL_MULTIPLIER_AOE}"
            )
        parts.append(
            f"откат "
            f"{max(700, self.cooldown - LIGHTNING_BALL_MULTIPLIER_COOLDOWN)} мс"
        )
        return ", ".join(parts)

    def level_up(self):
        self.level += 1

        self.damage += LIGHTNING_BALL_MULTIPLIER_DAMAGE

        self.cooldown = max(
            700, self.cooldown - LIGHTNING_BALL_MULTIPLIER_COOLDOWN
        )

        if self.level % 2 == 0:
            self.aoe_radius += LIGHTNING_BALL_MULTIPLIER_AOE

        return True

    @property
    def is_weapon(self):
        return True
