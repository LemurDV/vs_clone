import pygame

from settings import (
    ELITE_AGGRO_RADIUS,
    ENEMY_PROJECTILE_LIFETIME,
    ENEMY_PROJECTILE_MAX_DISTANCE,
    ENEMY_PROJECTILE_SPEED,
    GOBLIN_COMFORT_DISTANCE,
    GOBLIN_LIFETIME_MS,
    LIGHT_BLUE,
    RANGED_SHOOT_COOLDOWN,
    RANGED_SHOOT_RANGE,
)

from .enemy import Enemy
from .enemy_projectile import EnemyProjectile


class SlimeEnemy(Enemy):
    type_key = "slime"

    def __init__(self, x, y):
        super().__init__(x, y)


class BigSlimeEnemy(Enemy):
    """Крупный рядовой моб (бывший босс): медленный, но жирный и больно бьёт"""

    type_key = "big_slime"

    def __init__(self, x, y):
        super().__init__(x, y)


class BatEnemy(Enemy):
    type_key = "bat"

    def __init__(self, x, y):
        super().__init__(x, y)


class CasterEnemy(BatEnemy):
    """Дальнобойная мышь: постоянно сближается с игроком, а в радиусе
    стрельбы ещё и стреляет одиночными снарядами на ходу; при контакте
    бьёт как обычная мышь"""

    type_key = "caster"
    def __init__(self, x, y):
        super().__init__(x, y)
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

        # В радиусе стрельбы - стреляем на ходу, продолжая сближаться
        current_time = pygame.time.get_ticks()
        if (
            self.distance_to(player) <= self.shoot_range
            and current_time - self.last_shot_time > self.shoot_cooldown
        ):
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

        self.chase_and_attack(player)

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


class ZombieEnemy(Enemy):
    """Медленный танк: идёт неспешно, но бьёт больно и держит удар"""

    type_key = "zombie"

    def __init__(self, x, y):
        super().__init__(x, y)


class SkeletonEnemy(Enemy):
    type_key = "skeleton"

    def __init__(self, x, y):
        super().__init__(x, y)


class SkeletonArcherEnemy(CasterEnemy):
    """Дальнобойный скелет: поведение лучника наследует от кастер-мыши"""

    type_key = "skeleton_archer"

    def __init__(self, x, y):
        super().__init__(x, y)


class SkeletonKnightEnemy(Enemy):
    """Бронированный скелет: жирнее зомби и бьёт заметно больнее"""

    type_key = "skeleton_knight"

    def __init__(self, x, y):
        super().__init__(x, y)


class GhostEnemy(Enemy):
    """Быстрый, но хрупкий: догоняет игрока и норовит укусить"""

    type_key = "ghost"

    def __init__(self, x, y):
        super().__init__(x, y)


class MimicChestEnemy(Enemy):
    """Редкий жирный моб: медленный сундук-обманка с большим опытом"""

    type_key = "mimic_chest"

    def __init__(self, x, y):
        super().__init__(x, y)


class TreasureGoblin(Enemy):
    """Жадина-гоблин: убегает от игрока с добычей.

    Появляется только событием динамики рана, в обычном пуле не живёт.
    Через GOBLIN_LIFETIME_MS сбегает (без лута). Убить - жирный лут.
    Спрайт-заглушка: слизень, подкрашенный золотым.
    """

    type_key = "treasure_goblin"

    def __init__(self, x, y):
        super().__init__(x, y)
        self.born_time = pygame.time.get_ticks()
        tinted = self.sprite.copy()
        tinted.fill((255, 215, 0), special_flags=pygame.BLEND_MULT)
        self.sprite = tinted
        # Перекраска делает кэш вспышки урона неактуальным
        self._flash_sprite = None

    def update(self, game):
        if not self.active:
            return

        self.update_statuses(game)

        player = game.player
        if not (player and player.active):
            return

        # Сбежал с добычей: без лута, удалится в основном цикле
        if pygame.time.get_ticks() - self.born_time > GOBLIN_LIFETIME_MS:
            self.destroy()
            return

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        distance = max(0.1, (dx**2 + dy**2) ** 0.5)
        ux, uy = dx / distance, dy / distance

        if distance < GOBLIN_COMFORT_DISTANCE:
            # Игрок близко: бегство по прямой от него
            move_x, move_y = -ux, -uy
        else:
            # Достаточно далеко: уходит по дуге, оставаясь на экране
            move_x, move_y = -uy, ux
            if distance > GOBLIN_COMFORT_DISTANCE:
                # Лёгкий дрейф обратно к комфортной дистанции
                move_x += ux * 0.15
                move_y += uy * 0.15

        step = self.speed * self.speed_factor()
        self.move(move_x * step, move_y * step)
