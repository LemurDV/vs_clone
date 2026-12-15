import math
import random

from loguru import logger
import pygame

from entities.enemies import BatEnemy, BigSlimeEnemy, CasterEnemy, SlimeEnemy
from entities.enemy_affixes import pick_affixes
from entities.enemy_rarity import (
    ELITE_RARITIES,
    ELITE_RARITY_LIST,
)
from settings import (
    DESPAWN_DISTANCE,
    DIFFICULTY_TIER_DAMAGE_BONUS,
    DIFFICULTY_TIER_HEALTH_BONUS,
    DIFFICULTY_TIER_INTERVAL,
    ELITE_DESPAWN_DISTANCE,
    ELITE_EPIC_WEIGHT_RISE,
    ELITE_LEGENDARY_WEIGHT_RISE,
    ELITE_MAX_ON_MAP,
    ELITE_RARE_WEIGHT_DROP,
    ELITE_SPAWN_INTERVAL,
    MAX_ENEMIES_ON_SCREEN,
    RANGED_ENEMY_EVERY,
    SPAWN_MAX_DISTANCE,
    SPAWN_MIN_DISTANCE,
)
from systems.spatial_grid import SpatialGrid


class EnemyManager:
    def __init__(self, start_tier: int = 1):
        self.enemies = []
        self._active_enemies = []
        self.spatial_grid = SpatialGrid()
        self.start_time = pygame.time.get_ticks()
        self.current_difficulty = 1.0
        self.difficulty_check_time = 0
        self.elapsed_minutes = 0
        # Стартовый тир выбранной сложности, дальше растёт со временем
        self.difficulty_tier = start_tier
        self.last_elite_spawn_time = pygame.time.get_ticks()
        self.spawn_counter = 0

        # Настройки прогрессии сложности
        self.difficulty_increase_interval = 60000  # Каждую минуту (60000 мс)
        self.difficulty_increase_amount = 0.2

        # Множители для разных параметров врагов:
        # выбранная сложность сразу даёт буст за каждый тир выше первого
        self.health_multiplier = 1.0 + DIFFICULTY_TIER_HEALTH_BONUS * (
            start_tier - 1
        )
        self.damage_multiplier = 1.0 + DIFFICULTY_TIER_DAMAGE_BONUS * (
            start_tier - 1
        )
        self.experience_multiplier = 1.0  # Начинаем с 1.0!
        self.speed_multiplier = 1.0

        # На сколько увеличивать каждый множитель за минуту
        self.health_increase_per_minute = 0.25  # +25% здоровья в минуту
        self.damage_increase_per_minute = 0.12  # +12% урона в минуту
        self.exp_increase_per_minute = 20.0
        self.speed_increase_per_minute = 0.05  # +5% скорости в минуту

    @property
    def active_enemies(self):
        return self._active_enemies

    def refresh_active(self):
        """Пересобрать кэш активных врагов (вызывается раз в кадр)"""
        self._active_enemies = [enemy for enemy in self.enemies if enemy.active]

    def rebuild_grid(self):
        """Перестроить spatial grid по текущим позициям врагов"""
        self.spatial_grid.rebuild(self.enemies)

    def despawn_far(self, player):
        """Удалить врагов, ушедших от игрока дальше лимита деспавна.

        Элиты - 'жители мира', живут дольше обычных врагов.
        """
        for enemy in self.enemies[:]:
            limit = (
                ELITE_DESPAWN_DISTANCE if enemy.is_elite else DESPAWN_DISTANCE
            )
            if enemy.distance_to(player) > limit:
                self.enemies.remove(enemy)

    def update_difficulty(self, player):
        """Обновляем сложность с течением времени"""
        current_time = pygame.time.get_ticks()
        new_elapsed_minutes = (current_time - self.start_time) // 60000

        if new_elapsed_minutes > self.elapsed_minutes:
            self.elapsed_minutes = new_elapsed_minutes

            self.current_difficulty += self.difficulty_increase_amount
            self.health_multiplier += self.health_increase_per_minute
            self.damage_multiplier += self.damage_increase_per_minute
            self.experience_multiplier += self.exp_increase_per_minute
            self.speed_multiplier += self.speed_increase_per_minute

            logger.info(f"Сложность увеличена! Минута #{self.elapsed_minutes}")
            logger.info(f"Множитель опыта: x{self.experience_multiplier:.1f}")
            logger.info(f"Множитель здоровья: x{self.health_multiplier:.1f}")
            logger.info(f"Текущая сложность: {self.current_difficulty:.1f}")

        new_tier = (
            current_time - self.start_time
        ) // DIFFICULTY_TIER_INTERVAL + 1
        if new_tier > self.difficulty_tier:
            self.difficulty_tier = new_tier
            self.health_multiplier += DIFFICULTY_TIER_HEALTH_BONUS
            self.damage_multiplier += DIFFICULTY_TIER_DAMAGE_BONUS
            logger.info(f"Уровень сложности: {self.difficulty_tier}!")

    def try_spawn_elite(self, player, current_time):
        """Раз в ELITE_SPAWN_INTERVAL спавнить элиту около игрока"""
        if current_time - self.last_elite_spawn_time < ELITE_SPAWN_INTERVAL:
            return

        self.last_elite_spawn_time = current_time
        self.spawn_elite(player)

    def spawn_elite(self, player):
        """Создать элитного врага со случайной редкостью"""
        elite_count = sum(1 for enemy in self.enemies if enemy.is_elite)
        if elite_count >= ELITE_MAX_ON_MAP:
            return

        x, y = self.randomize_x_y(player)
        base_enemy = random.choice((SlimeEnemy(x, y), BatEnemy(x, y)))

        # Сначала общая сложность забега, затем множители редкости
        self.apply_difficulty_modifiers(base_enemy)
        rarity = random.choices(
            ELITE_RARITY_LIST, weights=self.elite_rarity_weights()
        )[0]
        base_enemy.apply_elite(rarity)
        profile = ELITE_RARITIES[rarity]

        base_enemy.affixes = pick_affixes(profile.affix_count)
        for affix in base_enemy.affixes:
            affix.on_attach(base_enemy)

        logger.info(
            f"Спавн элиты: {base_enemy.__class__.__name__} "
            f"({rarity.value}), HP: {base_enemy.health}, "
            f"аффиксы: {[affix.name for affix in base_enemy.affixes]}"
        )
        self.enemies.append(base_enemy)

    def randomize_x_y(self, player):
        """Точка на кольце вокруг игрока за пределами экрана"""
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(SPAWN_MIN_DISTANCE, SPAWN_MAX_DISTANCE)
        x = player.rect.centerx + math.cos(angle) * distance
        y = player.rect.centery + math.sin(angle) * distance

        return int(x), int(y)

    def elite_rarity_weights(self) -> list[int]:
        """Веса редкостей элиток: чем выше тир, тем реже редкие.

        Базовые веса (70/25/5) сдвигаются к эпик/легендарным с каждым
        тиром сложности.
        """
        tier_shift = self.difficulty_tier - 1
        return [
            max(10, 70 - ELITE_RARE_WEIGHT_DROP * tier_shift),
            25 + ELITE_EPIC_WEIGHT_RISE * tier_shift,
            5 + ELITE_LEGENDARY_WEIGHT_RISE * tier_shift,
        ]

    def spawn_enemy(self, current_level: int, player):
        """Создание нового врага с учетом сложности"""
        self.update_difficulty(player)

        max_enemies = MAX_ENEMIES_ON_SCREEN + (current_level * 5)
        if len(self.enemies) >= max_enemies:
            return

        x, y = self.randomize_x_y(player)
        base_enemy = self.pick_enemy_type(x, y)

        # Применяем множители сложности
        self.apply_difficulty_modifiers(base_enemy)
        self.enemies.append(base_enemy)

    def pick_enemy_type(self, x, y):
        """Каждый N-й спавн - дальнобойный, остальные - взвешенный пул"""
        self.spawn_counter += 1
        if self.spawn_counter % RANGED_ENEMY_EVERY == 0:
            return CasterEnemy(x, y)

        roll = random.random()
        if roll < 0.5:
            return SlimeEnemy(x, y)
        elif roll < 0.85:
            return BatEnemy(x, y)
        return BigSlimeEnemy(x, y)

    def apply_difficulty_modifiers(self, enemy):
        """Применяем модификаторы сложности к врагу"""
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
