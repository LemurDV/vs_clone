from dataclasses import dataclass


@dataclass(frozen=True)
class PowerOrb:
    """Сфера силы: подбираемый бонус, падающий с врагов.

    Мгновенные сферы (duration_ms = 0) применяются при подборе и не
    показываются в HUD; временные активируют бафф через BuffManager -
    повторный подбор не стакается, а обновляет таймер.
    """

    id: str
    name: str
    description: str
    # Цвет сферы-плейсхолдера и индикатора в HUD
    color: tuple
    # Длительность баффа в мс; 0 - мгновенная сфера
    duration_ms: int = 0
    damage_multiplier: float = 1.0
    cooldown_multiplier: float = 1.0
    speed_multiplier: float = 1.0


# Длительность временных баффов
POWER_BUFF_DURATION_MS = 30_000

# Реестр сфер: временные баффы в стиле D3-пилонов, мгновенные - в стиле VS
POWER_ORB_TYPES = {
    # Мгновенные
    "magnetism": PowerOrb(
        id="magnetism",
        name="Сфера магнетизма",
        description="Притягивает весь лут на карте к герою",
        color=(120, 220, 255),
    ),
    "bomb": PowerOrb(
        id="bomb",
        name="Сфера взрыва",
        description="Большой урон всем врагам вокруг точки подбора",
        color=(255, 90, 40),
    ),
    # Временные баффы (30с)
    "power": PowerOrb(
        id="power",
        name="Сфера силы",
        description="Урон x2 на 30 секунд",
        color=(220, 60, 60),
        duration_ms=POWER_BUFF_DURATION_MS,
        damage_multiplier=2.0,
    ),
    "haste": PowerOrb(
        id="haste",
        name="Сфера ярости",
        description="Скорость атаки x2 на 30 секунд",
        color=(255, 200, 60),
        duration_ms=POWER_BUFF_DURATION_MS,
        cooldown_multiplier=0.5,
    ),
    "speed": PowerOrb(
        id="speed",
        name="Сфера скорости",
        description="+30% скорости передвижения на 30 секунд",
        color=(90, 230, 110),
        duration_ms=POWER_BUFF_DURATION_MS,
        speed_multiplier=1.3,
    ),
}

POWER_ORB_IDS = set(POWER_ORB_TYPES)

# --- Числа (константы для кода) ---

# Бомба: радиус поражения и доля урона героя (урон = доля x get_damage)
BOMB_RADIUS = 500  # px
BOMB_DAMAGE_PLAYER_RATIO = 100.0

# --- Шансы дропа ---

# Обычные мобы: редкий шанс сферы
POWER_ORB_DROP_CHANCE_NORMAL = 0.005
# Элитки: шанс по редкости (ключ drop_key)
POWER_ORB_ELITE_CHANCES = {
    "rare": 0.15,
    "epic": 0.25,
    "legendary": 0.4,
}
# Мимик-сундук: повышенный шанс
POWER_ORB_MIMIC_CHANCE = 0.3

# Отладка: спавн сфер по клавише O (только на время разработки)
DEBUG_POWER_ORB = True
