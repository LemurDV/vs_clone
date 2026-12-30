from dataclasses import dataclass

from settings.colors import (
    BLUE,
    DARK_GREEN,
    GREEN,
    ORANGE,
    PURPLE,
    RED,
    WHITE,
    YELLOW,
)


# Враги и спавн: интервал и лимит задаёт выбранная сложность (DIFFICULTY_TIERS)
BASE_ENEMIES_NUMBER = 100

# Дополнительный лимит врагов за каждый уровень игрока
MAX_ENEMIES_EXTRA_PER_LEVEL = 5


@dataclass(frozen=True)
class EnemyType:
    """Статы и внешний вид моба.

    Поведение (стрельба, агрессия и т.п.) живёт в классах entities/enemies.py,
    реестр - только данные. Класс связан с записью через атрибут type_key.
    """

    sprite: str
    color: tuple
    width: int
    height: int
    health: int
    damage: int
    experience: int
    speed: float
    spawn_weight: float  # вес в пуле обычных спавнов
    title: str  # имя типа моба для имён элиток и HUD
    min_tier: int = 1  # сложность, с которой тип появляется в спавнах


ENEMY_TYPES = {
    "slime": EnemyType(
        sprite="assets/enemies/slime.png",
        color=GREEN,
        width=25,
        height=25,
        health=60,
        damage=8,
        experience=2,
        speed=0.5,
        spawn_weight=50,
        title="Слизень",
    ),
    "big_slime": EnemyType(
        sprite="assets/enemies/boss_slime.png",
        color=GREEN,
        width=40,
        height=40,
        health=120,
        damage=12,
        experience=15,
        speed=0.4,
        spawn_weight=15,
        title="Большой слизень",
    ),
    "bat": EnemyType(
        sprite="assets/enemies/bat.png",
        color=RED,
        width=20,
        height=20,
        health=50,
        damage=6,
        experience=5,
        speed=0.8,
        spawn_weight=35,
        title="Летучая мышь",
    ),
    # Дальнобойная мышь: статы и спрайт как у обычной, поведение - в классе
    "caster": EnemyType(
        sprite="assets/enemies/bat.png",
        color=RED,
        width=20,
        height=20,
        health=50,
        damage=6,
        experience=8,
        speed=0.8,
        spawn_weight=10,
        title="Летучая мышь",
        min_tier=2,
    ),
    "zombie": EnemyType(
        sprite="assets/enemies/zombie.png",
        color=DARK_GREEN,
        width=26,
        height=26,
        health=90,
        damage=10,
        experience=3,
        speed=0.3,
        spawn_weight=40,
        title="Зомби",
        min_tier=2,
    ),
    "skeleton": EnemyType(
        sprite="assets/enemies/skeleton.png",
        color=WHITE,
        width=22,
        height=22,
        health=45,
        damage=9,
        experience=4,
        speed=0.6,
        spawn_weight=35,
        title="Скелет",
        min_tier=2,
    ),
    # Дальнобойный скелет: поведение лучника в классе (наследует кастер-мышь)
    "skeleton_archer": EnemyType(
        sprite="assets/enemies/skeleton_archer.png",
        color=WHITE,
        width=22,
        height=22,
        health=55,
        damage=8,
        experience=8,
        speed=0.7,
        spawn_weight=8,
        title="Скелет-лучник",
        min_tier=2,
    ),
    "skeleton_knight": EnemyType(
        sprite="assets/enemies/skeleton_knight.png",
        color=BLUE,
        width=28,
        height=28,
        health=160,
        damage=16,
        experience=12,
        speed=0.45,
        spawn_weight=10,
        title="Скелет-рыцарь",
        min_tier=3,
    ),
    "ghost": EnemyType(
        sprite="assets/enemies/ghoste.png",
        color=PURPLE,
        width=20,
        height=20,
        health=35,
        damage=7,
        experience=6,
        speed=1.1,
        spawn_weight=20,
        title="Призрак",
    ),
    "mimic_chest": EnemyType(
        sprite="assets/enemies/mimic_chest.png",
        color=ORANGE,
        width=30,
        height=30,
        health=220,
        damage=20,
        experience=40,
        speed=0.35,
        spawn_weight=2,  # сундук редкий и как моб, и как элитка
        title="Мимик",
        min_tier=3,
    ),
    # Жадина-гоблин появляется только событием динамики рана (класс
    # TreasureGoblin не входит в ENEMY_POOL): убегает с жирным лутом
    "treasure_goblin": EnemyType(
        sprite="assets/enemies/slime.png",  # заглушка арта: золотой слизень
        color=YELLOW,
        width=24,
        height=24,
        health=150,
        damage=5,
        experience=30,
        speed=1.4,
        spawn_weight=0,
        title="Жадина",
    ),
}

# Аффиксы элитных врагов (в стиле Diablo III)
AFFIX_FIRE_RADIUS = 120  # радиус взрыва "Огненного"
AFFIX_FIRE_DAMAGE = 20
AFFIX_SUMMON_INTERVAL = 4000  # ms между призывами "Призывателя"
AFFIX_SUMMON_SPREAD = 40  # разброс призванной свиты вокруг элиты, px
AFFIX_SWIFT_MAX_SPEED_BONUS = 0.8  # бонус скорости "Быстрого" при 0 HP

AFFIX_TELEPORT_INTERVAL = 4000  # ms между телепортами "Телепортатора"
AFFIX_TELEPORT_MIN_DISTANCE = 100  # кольцо вокруг игрока, px
AFFIX_TELEPORT_MAX_DISTANCE = 200

AFFIX_MORTAR_INTERVAL = 3000  # ms между выстрелами "Мортирщика"
AFFIX_MORTAR_SPEED_RATIO = 0.5  # скорость снаряда от обычной вражеской

AFFIX_REFLECT_RATIO = 0.15  # доля урона, возвращаемая "Отражающим"

# Плавный рост сложности: раз в минуту мир становится злее
DIFFICULTY_INCREASE_INTERVAL = 60_000  # ms между ступенями роста
DIFFICULTY_INCREASE_AMOUNT = 0.2  # рост числа "сложности" за ступень
DIFFICULTY_EXP_PER_MINUTE = 20.0  # рост множителя опыта за минуту
DIFFICULTY_SPEED_PER_MINUTE = 0.05  # +5% скорости мобов за минуту

# Спавн вокруг игрока за пределами экрана и деспавн ушедших далеко
SPAWN_MIN_DISTANCE = 460  # чуть больше половины ширины экрана
SPAWN_MAX_DISTANCE = 700
DESPAWN_DISTANCE = 1000

# Элитные враги (в стиле Diablo III): редкие, эпические, легендарные.
# Интервал спавна и лимит на карте - у каждой сложности свои
ELITE_AGGRO_RADIUS = 200  # радиус агрессии элиты
ELITE_DESPAWN_DISTANCE = 2000  # элиты живут дольше обычных

# Пак элиты (в стиле Diablo): предводитель + свита из 2-4 миньонов
ELITE_PACK_MIN = 2
ELITE_PACK_MAX = 4
ELITE_PACK_SPREAD = 60  # разброс миньонов вокруг предводителя, px
MINION_HEALTH_RATIO = 0.5  # доля множителей редкости у миньона
MINION_DAMAGE_RATIO = 0.5
MINION_SIZE_RATIO = 0.8  # миньон мельче обычного моба того же типа
ELITE_SIZE_RATIO = 1.4  # элита крупнее обычного моба того же типа

# Дальнобойные враги (стреляют только кастер - мышь с behavior в классе)
RANGED_SHOOT_RANGE = 250  # дистанция стрельбы
RANGED_SHOOT_COOLDOWN = 1500  # ms между выстрелами
ENEMY_PROJECTILE_SPEED = 4  # px за кадр
ENEMY_PROJECTILE_MAX_DISTANCE = 600
ENEMY_PROJECTILE_LIFETIME = 3000  # ms

@dataclass(frozen=True)
class DifficultyTier:
    """Сложность забега: ручки баланса под ступень экипировки.

    1 Лёгкая - от голого героя до фулла белых предметов; 2 Средняя -
    синие/начало фиолетовых; 3 Сложная - фиолетовые/начало оранжевых;
    4 Кошмар - оранжевые (полировка идеалов, эндгейм). Стартовый тир
    фиксирован на весь забег, внутри забега мобы крепнут по минутам.
    """

    name: str
    health_start: float
    health_per_minute: float
    damage_start: float
    damage_per_minute: float
    spawn_rate_ms: int
    max_enemies_base: int
    elite_interval_ms: int
    elite_max_on_map: int
    elite_rarity_weights: tuple[int, int, int]  # (rare, epic, legendary)


DIFFICULTY_TIERS = {
    1: DifficultyTier(
        name="Лёгкая",
        health_start=1.0,
        health_per_minute=0.15,
        damage_start=1.0,
        damage_per_minute=0.08,
        spawn_rate_ms=550,
        max_enemies_base=100,
        elite_interval_ms=45_000,
        elite_max_on_map=3,
        elite_rarity_weights=(85, 14, 1),
    ),
    2: DifficultyTier(
        name="Средняя",
        health_start=1.3,
        health_per_minute=0.25,
        damage_start=1.15,
        damage_per_minute=0.12,
        spawn_rate_ms=480,
        max_enemies_base=125,
        elite_interval_ms=38_000,
        elite_max_on_map=4,
        elite_rarity_weights=(70, 25, 5),
    ),
    3: DifficultyTier(
        name="Сложная",
        health_start=1.6,
        health_per_minute=0.35,
        damage_start=1.3,
        damage_per_minute=0.18,
        spawn_rate_ms=400,
        max_enemies_base=150,
        elite_interval_ms=35_000,
        elite_max_on_map=5,
        elite_rarity_weights=(55, 32, 13),
    ),
    4: DifficultyTier(
        name="Кошмар",
        health_start=2.0,
        health_per_minute=0.5,
        damage_start=1.5,
        damage_per_minute=0.25,
        spawn_rate_ms=320,
        max_enemies_base=180,
        elite_interval_ms=25_000,
        elite_max_on_map=6,
        elite_rarity_weights=(35, 40, 25),
    ),
}

ELITE_COIN_BONUS_PER_TIER = 0.25  # +25% золота с элит за тир сложности

# Уровни Кошмара: тиры 5-14 экстраполируются за пределы таблицы
# (план 2026-12-28-nightmare-levels; интерполяция рифтов - та же схема)
NIGHTMARE_MAX_LEVEL = 10
MAX_TIER = 4 + NIGHTMARE_MAX_LEVEL
# Клампы экстраполяции: интервалы не уходят в минус к высоким тирам
NIGHTMARE_SPAWN_RATE_MIN_MS = 100
NIGHTMARE_ELITE_INTERVAL_MIN_MS = 5000


def difficulty_tier_data(tier: int) -> DifficultyTier:
    """Данные сложности для любого тира 1..MAX_TIER.

    Тиры 1-4 - каноническая таблица; 5+ (Кошмар 1-10) - линейная
    экстраполяция по наклону тиров 3->4. Интервалы клампятся снизу,
    веса редкостей элиток не уходят в минус (сумма дрейфует -
    random.choices нормализует сам).
    """
    if tier <= 4:
        return DIFFICULTY_TIERS[tier]

    base = DIFFICULTY_TIERS[4]
    prev = DIFFICULTY_TIERS[3]
    levels = tier - 4  # номер уровня Кошмара

    def extrapolate(attr: str, clamp: float | None = None):
        slope = getattr(base, attr) - getattr(prev, attr)
        value = getattr(base, attr) + slope * levels
        return max(clamp, value) if clamp is not None else value

    weight_slopes = tuple(
        b - p
        for b, p in zip(
            base.elite_rarity_weights, prev.elite_rarity_weights
        )
    )
    weights = tuple(
        max(0, w + slope * levels)
        for w, slope in zip(base.elite_rarity_weights, weight_slopes)
    )
    return DifficultyTier(
        name=f"Кошмар {levels}",
        health_start=extrapolate("health_start"),
        health_per_minute=extrapolate("health_per_minute"),
        damage_start=extrapolate("damage_start"),
        damage_per_minute=extrapolate("damage_per_minute"),
        spawn_rate_ms=int(
            extrapolate("spawn_rate_ms", NIGHTMARE_SPAWN_RATE_MIN_MS)
        ),
        max_enemies_base=int(extrapolate("max_enemies_base")),
        elite_interval_ms=int(
            extrapolate("elite_interval_ms", NIGHTMARE_ELITE_INTERVAL_MIN_MS)
        ),
        elite_max_on_map=int(extrapolate("elite_max_on_map")),
        elite_rarity_weights=weights,
    )

# Отладочная стрелка к ближайшей элите (только на время разработки)
DEBUG_ELITE_ARROW = True
DEBUG_ELITE_ARROW_RADIUS = 120  # px от центра экрана до кончика стрелки
DEBUG_ELITE_ARROW_SIZE = 12  # размер треугольника

# Половина максимального размера врага - запас для broad-phase запросов сетки
ENEMY_HALF_SIZE_MARGIN = 24
