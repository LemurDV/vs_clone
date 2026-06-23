import random

from loguru import logger
import pygame

from entities.enemies import BatEnemy, BossSlimeEnemy, SlimeEnemy
from settings import MAX_ENEMIES_ON_SCREEN, SCREEN_HEIGHT, SCREEN_WIDTH


class EnemyManager:
    def __init__(self, difficulty=None):
        difficulty = difficulty or {}
        self.enemies = []
        self.start_time = pygame.time.get_ticks()
        self.current_difficulty = difficulty.get("multiplier", 1.0)
        self.elapsed_minutes = 0

        self.difficulty_increase_amount = 0.2
        self.health_multiplier = difficulty.get("health", 1.0)
        self.damage_multiplier = difficulty.get("damage", 1.0)
        self.experience_multiplier = difficulty.get("experience", 1.0)
        self.speed_multiplier = difficulty.get("speed", 1.0)
        self.spawn_multiplier = difficulty.get("spawn", 1.0)

        self.health_increase_per_minute = 0.15
        self.damage_increase_per_minute = 0.1
        self.exp_increase_per_minute = 0.35
        self.speed_increase_per_minute = 0.05

    @property
    def active_enemies(self):
        return [enemy for enemy in self.enemies if enemy.active]

    def update_difficulty(self, game=None):
        current_time = pygame.time.get_ticks()
        new_elapsed_minutes = (current_time - self.start_time) // 60000

        if new_elapsed_minutes > self.elapsed_minutes:
            self.spawn_boss(game)
            self.elapsed_minutes = new_elapsed_minutes
            self.current_difficulty += self.difficulty_increase_amount
            self.health_multiplier += self.health_increase_per_minute
            self.damage_multiplier += self.damage_increase_per_minute
            self.experience_multiplier += self.exp_increase_per_minute
            self.speed_multiplier += self.speed_increase_per_minute

            logger.info(f"Сложность увеличена. Минута #{self.elapsed_minutes}")

    def spawn_boss(self, game=None):
        x, y = self.randomize_x_y(game)
        boss = BossSlimeEnemy(x=x, y=y)
        self.enemies.append(boss)

    def randomize_x_y(self, game=None):
        screen_width = getattr(game, "screen_width", SCREEN_WIDTH)
        screen_height = getattr(game, "screen_height", SCREEN_HEIGHT)
        if game and getattr(game, "world_width", screen_width) > screen_width:
            margin = 80
            left = max(0, int(game.camera_x) - margin)
            right = min(
                game.world_width, int(game.camera_x) + screen_width + margin
            )
            top = max(0, int(game.camera_y) - margin)
            bottom = min(
                game.world_height, int(game.camera_y) + screen_height + margin
            )

            side = random.randint(0, 3)
            if side == 0:
                return random.randint(left, right), top
            if side == 1:
                return right, random.randint(top, bottom)
            if side == 2:
                return random.randint(left, right), bottom
            return left, random.randint(top, bottom)

        side = random.randint(0, 3)
        if side == 0:
            return random.randint(0, SCREEN_WIDTH), -20
        if side == 1:
            return SCREEN_WIDTH + 20, random.randint(0, SCREEN_HEIGHT)
        if side == 2:
            return random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT + 20
        return -20, random.randint(0, SCREEN_HEIGHT)

    def spawn_enemy(self, current_level: int, game=None):
        self.update_difficulty(game)

        max_enemies = int(
            (MAX_ENEMIES_ON_SCREEN + (current_level * 5))
            * self.spawn_multiplier
        )
        if len(self.enemies) >= max_enemies:
            return

        x, y = self.randomize_x_y(game)
        base_enemy = SlimeEnemy(x, y) if random.random() < 0.5 else BatEnemy(x, y)
        self.apply_difficulty_modifiers(base_enemy)
        self.enemies.append(base_enemy)

    def apply_difficulty_modifiers(self, enemy):
        enemy.health = int(enemy.health * self.health_multiplier)
        enemy.max_health = int(enemy.max_health * self.health_multiplier)
        enemy.damage = int(enemy.damage * self.damage_multiplier)
        enemy.experience_value = int(
            enemy.experience_value * self.experience_multiplier
        )
        enemy.speed = enemy.speed * self.speed_multiplier

    def get_current_difficulty_stats(self):
        return {
            "difficulty": self.current_difficulty,
            "exp_multiplier": self.experience_multiplier,
            "health_multiplier": self.health_multiplier,
            "damage_multiplier": self.damage_multiplier,
            "speed_multiplier": self.speed_multiplier,
            "elapsed_minutes": self.elapsed_minutes,
        }
