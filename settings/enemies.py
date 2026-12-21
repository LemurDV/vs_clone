from dataclasses import dataclass

from settings.colors import BLUE, DARK_GREEN, GREEN, ORANGE, PURPLE, RED, WHITE


# Враги и спавн
SPAWN_RATE = 400  # ms
MAX_ENEMIES_ON_SCREEN = 150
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
DIFFICULTY_HEALTH_PER_MINUTE = 0.25  # +25% здоровья мобов за минуту
DIFFICULTY_DAMAGE_PER_MINUTE = 0.12  # +12% урона мобов за минуту
DIFFICULTY_EXP_PER_MINUTE = 20.0  # рост множителя опыта за минуту
DIFFICULTY_SPEED_PER_MINUTE = 0.05  # +5% скорости мобов за минуту

# Спавн вокруг игрока за пределами экрана и деспавн ушедших далеко
SPAWN_MIN_DISTANCE = 460  # чуть больше половины ширины экрана
SPAWN_MAX_DISTANCE = 700
DESPAWN_DISTANCE = 1000

# Элитные враги (в стиле Diablo III): редкие, эпические, легендарные
ELITE_SPAWN_INTERVAL = 35_000  # ms между спавнами элит (пак жирнее одиночного)
ELITE_AGGRO_RADIUS = 200  # радиус агрессии элиты
ELITE_DESPAWN_DISTANCE = 2000  # элиты живут дольше обычных
ELITE_MAX_ON_MAP = 5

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

# Тиры сложности: каждые DIFFICULTY_TIER_INTERVAL мс мир становится злее -
# мобы жирнее, элитки редче, золото с элит обильнее
DIFFICULTY_TIER_INTERVAL = 120_000  # ms между тирами
DIFFICULTY_TIER_HEALTH_BONUS = 0.4  # разовый бамп множителя HP мобов за тир
DIFFICULTY_TIER_DAMAGE_BONUS = 0.2  # разовый бамп множителя урона за тир
ELITE_RARE_WEIGHT_FLOOR = 30  # редкие не исчезают совсем
ELITE_RARE_WEIGHT_DROP = 5  # вес редких элиток падает за тир
ELITE_EPIC_WEIGHT_RISE = 3  # вес эпических растёт за тир
ELITE_LEGENDARY_WEIGHT_RISE = 1  # вес легендарных растёт за тир
ELITE_COIN_BONUS_PER_TIER = 0.25  # +25% золота с элит за тир

# Отладочная стрелка к ближайшей элите (только на время разработки)
DEBUG_ELITE_ARROW = True
DEBUG_ELITE_ARROW_RADIUS = 120  # px от центра экрана до кончика стрелки
DEBUG_ELITE_ARROW_SIZE = 12  # размер треугольника

# Половина максимального размера врага - запас для broad-phase запросов сетки
ENEMY_HALF_SIZE_MARGIN = 24
