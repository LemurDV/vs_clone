import math
import random

from loguru import logger
import pygame

from entities.enemies import (
    BatEnemy,
    BigSlimeEnemy,
    CasterEnemy,
    GhostEnemy,
    MimicChestEnemy,
    SkeletonArcherEnemy,
    SkeletonEnemy,
    SkeletonKnightEnemy,
    SlimeEnemy,
    ZombieEnemy,
)
from entities.enemy_affixes import pick_affixes
from entities.enemy_rarity import (
    ELITE_RARITIES,
    ELITE_RARITY_LIST,
)
from settings import (
    DESPAWN_DISTANCE,
    DIFFICULTY_EXP_PER_MINUTE,
    DIFFICULTY_INCREASE_AMOUNT,
    DIFFICULTY_INCREASE_INTERVAL,
    DIFFICULTY_SPEED_PER_MINUTE,
    ELITE_DESPAWN_DISTANCE,
    ELITE_PACK_MAX,
    ELITE_PACK_MIN,
    ELITE_PACK_SPREAD,
    ENEMY_TYPES,
    MAX_ENEMIES_EXTRA_PER_LEVEL,
    RING_SPAWN_DISTANCE,
    SPAWN_ACCELERATION_FACTOR,
    SPAWN_MAX_DISTANCE,
    SPAWN_MIN_DISTANCE,
    SPAWN_PACK_CHANCE_MAX,
    SPAWN_PACK_CHANCE_PER_MINUTE,
    SPAWN_PACK_MIN_MINUTE,
    SPAWN_RATE_MIN_MS,
    SWARM_SPAWN_DISTANCE,
    WAVE_ARC_DEGREES,
    difficulty_tier_data,
)
from systems.spatial_grid import SpatialGrid


# Пул обычных спавнов; веса берутся из ENEMY_TYPES[type_key].spawn_weight
ENEMY_POOL = (
    SlimeEnemy,
    BigSlimeEnemy,
    BatEnemy,
    CasterEnemy,
    ZombieEnemy,
    SkeletonEnemy,
    SkeletonArcherEnemy,
    SkeletonKnightEnemy,
    GhostEnemy,
    MimicChestEnemy,
)


class EnemyManager:
    def __init__(self, start_tier: int = 1):
        self.enemies = []
        self._active_enemies = []
        self.spatial_grid = SpatialGrid()
        self.start_time = pygame.time.get_ticks()
        self.current_difficulty = 1.0
        self.difficulty_check_time = 0
        self.elapsed_minutes = 0
        # Стартовый тир выбранной сложности: фиксирован на весь забег
        self.difficulty_tier = start_tier
        self.tier_data = difficulty_tier_data(start_tier)
        self.last_elite_spawn_time = pygame.time.get_ticks()

        # Настройки прогрессии сложности
        self.difficulty_increase_interval = DIFFICULTY_INCREASE_INTERVAL
        self.difficulty_increase_amount = DIFFICULTY_INCREASE_AMOUNT

        # Множители врагов: выбранная сложность задаёт старт и минутный рост
        self.health_multiplier = self.tier_data.health_start
        self.damage_multiplier = self.tier_data.damage_start
        self.experience_multiplier = 1.0  # Начинаем с 1.0!
        self.speed_multiplier = 1.0

        # На сколько увеличивать каждый множитель за минуту
        self.health_increase_per_minute = self.tier_data.health_per_minute
        self.damage_increase_per_minute = self.tier_data.damage_per_minute
        self.exp_increase_per_minute = DIFFICULTY_EXP_PER_MINUTE
        self.speed_increase_per_minute = DIFFICULTY_SPEED_PER_MINUTE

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
        new_elapsed_minutes = (
            current_time - self.start_time
        ) // DIFFICULTY_INCREASE_INTERVAL

        if new_elapsed_minutes > self.elapsed_minutes:
            self.elapsed_minutes = new_elapsed_minutes

            self.current_difficulty += self.difficulty_increase_amount
            self.health_multiplier += self.health_increase_per_minute
            self.damage_multiplier += self.damage_increase_per_minute
            self.experience_multiplier += self.exp_increase_per_minute
            self.speed_multiplier += self.speed_increase_per_minute

            logger.info("=================================")
            logger.info(f"Сложность увеличена! Минута #{self.elapsed_minutes}")
            logger.info(f"Множитель опыта: x{self.experience_multiplier:.1f}")
            logger.info(f"Множитель здоровья: x{self.health_multiplier:.1f}")
            logger.info(f"Текущая сложность: {self.current_difficulty:.1f}")
            logger.info("=================================\n")

    def try_spawn_elite(self, player, current_time):
        """Раз в элитный интервал выбранной сложности спавнить элиту"""
        if current_time - self.last_elite_spawn_time < (
            self.tier_data.elite_interval_ms
        ):
            return

        self.last_elite_spawn_time = current_time
        self.spawn_elite(player)

    def spawn_elite(self, player):
        """Создать элитного врага со случайной редкостью"""
        elite_count = sum(1 for enemy in self.enemies if enemy.is_elite)
        if elite_count >= self.tier_data.elite_max_on_map:
            return

        x, y = self.randomize_x_y(player)
        # Элитой может стать любой тип: тот же взвешенный выбор, что
        # и для обычных волн
        base_enemy = self.pick_enemy_type(x, y)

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

        logger.info("=========================================")
        logger.info(
            f"Спавн элиты: {base_enemy.__class__.__name__} "
            f"({rarity.value}), HP: {base_enemy.health}, "
            f"аффиксы: {[affix.name for affix in base_enemy.affixes]}"
        )
        self.enemies.append(base_enemy)
        self.spawn_minion_pack(base_enemy, rarity)
        logger.info("=========================================\n")

    def spawn_minion_pack(self, leader, rarity):
        """Свита элиты в стиле Diablo: 2-4 усиленных миньона вперемешку.

        Тип каждого миньона выбирается случайно по весам спавна, поэтому
        у слайма-элиты в свите могут быть мыши и зомби. Миньоны жирнее
        обычных мобов, но без аффиксов и элитного дропа - ресурсы падают
        только с предводителя.
        """
        count = random.randint(ELITE_PACK_MIN, ELITE_PACK_MAX)
        for _ in range(count):
            mx = leader.x + random.randint(-ELITE_PACK_SPREAD, ELITE_PACK_SPREAD)
            my = leader.y + random.randint(-ELITE_PACK_SPREAD, ELITE_PACK_SPREAD)
            minion = self.pick_enemy_type(mx, my)
            self.apply_difficulty_modifiers(minion)
            minion.apply_minion(rarity)
            minion.escort_color = ELITE_RARITIES[rarity].color
            minion.pack_leader = leader
            self.enemies.append(minion)

        logger.info(
            f"Свита элиты: {count} миньонов "
            f"({[m.__class__.__name__ for m in self.enemies[-count:]]})"
        )

    def randomize_x_y(self, player):
        """Точка на кольце вокруг игрока за пределами экрана"""
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(SPAWN_MIN_DISTANCE, SPAWN_MAX_DISTANCE)
        x = player.rect.centerx + math.cos(angle) * distance
        y = player.rect.centery + math.sin(angle) * distance

        return int(x), int(y)

    def elite_rarity_weights(self) -> list[int]:
        """Веса редкостей элиток выбранной сложности.

        Чем выше сложность, тем меньше редких и больше эпик/легендарных.
        """
        return list(self.tier_data.elite_rarity_weights)

    def spawn_enemy(self, current_level: int, player):
        """Создание нового врага с учетом сложности"""
        self.update_difficulty(player)

        max_enemies = self.tier_data.max_enemies_base + (
            current_level * MAX_ENEMIES_EXTRA_PER_LEVEL
        )
        if len(self.enemies) >= max_enemies:
            return

        x, y = self.randomize_x_y(player)
        base_enemy = self.pick_enemy_type(x, y)

        # Применяем множители сложности
        self.apply_difficulty_modifiers(base_enemy)
        self.enemies.append(base_enemy)

    def pick_enemy_type(self, x, y):
        """Взвешенный выбор моба: веса в реестре ENEMY_TYPES.spawn_weight.

        Пул ограничен сложностью: тяжёлые типы появляются со своих тиров.
        """
        pool = [
            enemy_class
            for enemy_class in ENEMY_POOL
            if ENEMY_TYPES[enemy_class.type_key].min_tier
            <= self.difficulty_tier
        ]
        weights = [
            ENEMY_TYPES[enemy_class.type_key].spawn_weight
            for enemy_class in pool
        ]
        enemy_class = random.choices(pool, weights=weights)[0]
        return enemy_class(x, y)

    # --- Динамика рана: ускорение спавна, волны, события ---

    def effective_spawn_rate_ms(self) -> int:
        """Интервал обычного спавна с учётом прожитых минут.

        Каждая минута ускоряет спавн, кламп снизу защищает от
        непрерывного потока на поздних минутах.
        """
        factor = SPAWN_ACCELERATION_FACTOR**self.elapsed_minutes
        return max(SPAWN_RATE_MIN_MS, int(self.tier_data.spawn_rate_ms * factor))

    def spawn_pack_chance(self) -> float:
        """Шанс, что обычный спавн придёт пачкой из двух мобов"""
        if self.elapsed_minutes < SPAWN_PACK_MIN_MINUTE:
            return 0.0
        minutes = self.elapsed_minutes - SPAWN_PACK_MIN_MINUTE
        return min(
            SPAWN_PACK_CHANCE_MAX,
            minutes * SPAWN_PACK_CHANCE_PER_MINUTE,
        )

    def _spawn_type_at(self, enemy_class, x, y, hp_ratio=1.0):
        """Создать моба конкретного класса с множителями сложности"""
        enemy = enemy_class(x, y)
        self.apply_difficulty_modifiers(enemy)
        if hp_ratio != 1.0:
            enemy.health = max(1, int(enemy.health * hp_ratio))
            enemy.max_health = max(1, int(enemy.max_health * hp_ratio))
        self.enemies.append(enemy)
        return enemy

    def spawn_arc(self, player, count, arc_degrees=WAVE_ARC_DEGREES):
        """Волна: плотная дуга мобов со случайной стороны от игрока"""
        center_angle = random.uniform(0, 2 * math.pi)
        arc = math.radians(arc_degrees)
        for index in range(count):
            share = index / max(1, count - 1) if count > 1 else 0.5
            angle = center_angle - arc / 2 + arc * share
            angle += random.uniform(-0.03, 0.03)
            distance = random.uniform(SPAWN_MIN_DISTANCE, SPAWN_MAX_DISTANCE)
            x = player.rect.centerx + math.cos(angle) * distance
            y = player.rect.centery + math.sin(angle) * distance
            self._spawn_type_at(self.pick_enemy_type, int(x), int(y))

    def spawn_ring(self, player, count, spawn_distance=RING_SPAWN_DISTANCE):
        """Кольцо окружения: мобы равномерно по кругу вокруг игрока"""
        offset = random.uniform(0, 2 * math.pi)
        for index in range(count):
            angle = offset + 2 * math.pi * index / count
            x = player.rect.centerx + math.cos(angle) * spawn_distance
            y = player.rect.centery + math.sin(angle) * spawn_distance
            self._spawn_type_at(self.pick_enemy_type, int(x), int(y))

    def spawn_cluster(self, player, count, spawn_distance=SWARM_SPAWN_DISTANCE,
                      hp_ratio=1.0, enemy_class=None):
        """Рой: куча мобов из одной точки на кольце спавна"""
        angle = random.uniform(0, 2 * math.pi)
        center_x = player.rect.centerx + math.cos(angle) * spawn_distance
        center_y = player.rect.centery + math.sin(angle) * spawn_distance
        for _ in range(count):
            x = center_x + random.randint(-40, 40)
            y = center_y + random.randint(-40, 40)
            self._spawn_type_at(
                enemy_class or self.pick_enemy_type, int(x), int(y),
                hp_ratio=hp_ratio,
            )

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
