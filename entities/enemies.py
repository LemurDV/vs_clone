import pygame

from settings import (
    ELITE_AGGRO_RADIUS,
    ENEMY_PROJECTILE_LIFETIME,
    ENEMY_PROJECTILE_MAX_DISTANCE,
    ENEMY_PROJECTILE_SPEED,
    GREEN,
    LIGHT_BLUE,
    RANGED_SHOOT_COOLDOWN,
    RANGED_SHOOT_RANGE,
    RED,
)

from .enemy import Enemy
from .enemy_projectile import EnemyProjectile


class SlimeEnemy(Enemy):
    def __init__(self, x, y):
        super().__init__(
            x=x,
            y=y,
            width=25,
            height=25,
            color=GREEN,
            health=30,
            damage=8,
            experience_value=2,
            sprite_path="assets/enemies/slime.png",
        )
        self.speed = 0.5


class BigSlimeEnemy(Enemy):
    """Крупный рядовой моб (бывший босс): медленный, но жирный и больно бьёт"""

    def __init__(self, x, y):
        super().__init__(
            x=x,
            y=y,
            width=40,
            height=40,
            color=GREEN,
            health=60,
            damage=12,
            experience_value=15,
            sprite_path="assets/enemies/boss_slime.png",
        )
        self.speed = 0.4


class BatEnemy(Enemy):
    def __init__(self, x, y):
        super().__init__(
            x=x,
            y=y,
            width=20,
            height=20,
            color=RED,
            health=25,
            damage=6,
            experience_value=5,
            sprite_path="assets/enemies/bat.png",
        )
        self.speed = 0.8


class CasterEnemy(BatEnemy):
    """Дальнобойная мышь: в радиусе стрельбы останавливается и стреляет
    одиночными снарядами; при контакте бьёт как обычная мышь"""

    def __init__(self, x, y):
        super().__init__(x, y)
        self.experience_value = 8
        self.shoot_range = RANGED_SHOOT_RANGE
        self.shoot_cooldown = RANGED_SHOOT_COOLDOWN
        self.last_shot_time = 0
        self.projectile_speed = ENEMY_PROJECTILE_SPEED
        self.projectile_max_distance = ENEMY_PROJECTILE_MAX_DISTANCE
        self.projectile_lifetime = ENEMY_PROJECTILE_LIFETIME

    def update(self, game):
        """Обновление дальнобойного врага"""
        if not self.active:
            return

        self.update_statuses(game)

        for affix in self.affixes:
            affix.on_update(self, game)

        player = game.player
        if not (player and player.active):
            return

        # Элитный кастер агрится так же, как обычная элита
        if self.is_elite and not self.aggressive:
            if self.distance_to(player) <= ELITE_AGGRO_RADIUS:
                self.aggressive = True
            else:
                return

        # Вне дистанции стрельбы - догоняет как обычный враг
        if self.distance_to(player) > self.shoot_range:
            self.chase_and_attack(player)
            return

        # В дистанции - стоит, контактный урон сохраняется
        if self.check_collision(player):
            self.attack(player)

        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shoot_cooldown:
            self.last_shot_time = current_time
            game.enemy_projectiles.append(
                EnemyProjectile(
                    self.rect.centerx,
                    self.rect.centery,
                    player.rect.centerx,
                    player.rect.centery,
                    self.damage,
                    self.projectile_speed,
                    self.projectile_max_distance,
                    self.projectile_lifetime,
                )
            )

    def draw(self, screen, camera):
        """Отрисовка с маркером дальнобойного"""
        center = camera.apply_point(*self.rect.center)
        pygame.draw.circle(
            screen,
            LIGHT_BLUE,
            (int(center[0]), int(center[1])),
            self.rect.width // 2 + 4,
            1,
        )
        super().draw(screen, camera)
