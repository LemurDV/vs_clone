# Элементы (самоцветы): эффекты, масштабируемые уровнем самоцвета
FIRE_MAX_LEVEL = 5

# Базовый шаг эффекта: за каждый уровень самоцвета +10% к шансу поджога
# и +10% урона оружия в тик горения; на 5 уровне - потолок 50%
FIRE_EFFECT_STEP = 0.1
FIRE_MAX_CHANCE = 0.5


def fire_burn_chance(level: int) -> float:
    """Шанс поджога при попадании (уровень 1 - 10%, уровень 5 - 50%)"""
    return min(FIRE_MAX_CHANCE, FIRE_EFFECT_STEP * level)


def fire_burn_damage_ratio(level: int) -> float:
    """Доля урона оружия в одном тике горения (уровень 5 - 50%)"""
    return FIRE_EFFECT_STEP * level


# Токсик: шанс отравить врага и доля урона оружия в тик яда
TOXIC_MAX_LEVEL = 5
TOXIC_CHANCE_STEP = 0.15  # шанс яда за уровень (5 ур. - 75%)
TOXIC_DAMAGE_STEP = 0.15  # доля урона оружия в тик яда (5 ур. - 75%)
# Баланс дотов (план 2026-12-28-dot-unification): полный стак яда
# 3.75 урона оружия/с - на уровне огня (4.0), выше крови (2.25)


def toxic_poison_chance(level: int) -> float:
    return min(1.0, TOXIC_CHANCE_STEP * level)


def toxic_poison_damage_ratio(level: int) -> float:
    return TOXIC_DAMAGE_STEP * level


# Кровь: кровотечение при попадании + лечение за каждый удар
BLOOD_MAX_LEVEL = 5
BLOOD_CHANCE_STEP = 0.15  # шанс кровотечения за уровень (5 ур. - 75%)
BLOOD_DAMAGE_STEP = 0.45  # доля урона оружия в тик кровотечения (5 ур. - 225%)
# Баланс дотов (план 2026-12-28-dot-unification): полный стак крови
# 3.4 урона оружия/с - ниже огня (4.0) и яда (3.75); компенсация -
# лечение за удар и Кровопийца (выживание)
BLOOD_HEAL_STEP = 0.05  # доля урона удара в лечение за попадание


def blood_bleed_chance(level: int) -> float:
    return min(1.0, BLOOD_CHANCE_STEP * level)


def blood_bleed_damage_ratio(level: int) -> float:
    return BLOOD_DAMAGE_STEP * level


def blood_heal_ratio(level: int) -> float:
    return BLOOD_HEAL_STEP * level


# Вода: всплеск при попадании - урон врагам вокруг цели
WATER_MAX_LEVEL = 5
WATER_CHANCE_STEP = 0.1  # шанс всплеска за уровень (5 ур. - 50%)
WATER_SPLASH_RADIUS = 50  # радиус всплеска, px
WATER_SPLASH_RATIO = 0.5  # доля урона удара соседям


def water_splash_chance(level: int) -> float:
    return min(1.0, WATER_CHANCE_STEP * level)


# Ветер: пассивный стат - +3% к шансу и урону крита за уровень самоцвета
# (5 уровень - 15%)
WIND_MAX_LEVEL = 5
WIND_CRIT_STEP = 0.03


# Самоцветы: по камню на каждый элемент. Камень вставляется в сокет
# оружия героя в мете и даёт элемент на весь забег (уровень камня = уровень)
GEM_FIRE = "fire"
GEM_TOXIC = "toxic"
GEM_BLOOD = "blood"
GEM_WATER = "water"
GEM_WIND = "wind"
GEM_IDS = {GEM_FIRE, GEM_TOXIC, GEM_BLOOD, GEM_WATER, GEM_WIND}

# Спрайты самоцветов для лута и UI
GEM_SPRITES = {
    GEM_FIRE: "assets/elements/fire.png",
    GEM_TOXIC: "assets/elements/toxic.png",
    GEM_BLOOD: "assets/elements/blood.png",
    GEM_WATER: "assets/elements/water.png",
    GEM_WIND: "assets/elements/wind.png",
}

# Короткие имена элементов для UI сокетов и выбора камня
GEM_UI_NAMES = {
    GEM_FIRE: "Огонь",
    GEM_TOXIC: "Яд",
    GEM_BLOOD: "Кровь",
    GEM_WATER: "Вода",
    GEM_WIND: "Ветер",
}

# Самоцветы падают только на Кошмаре (тир 4): фиксированные шансы
# с эпических и легендарных элиток. Редкие элитки камней не дают.
GEM_NIGHTMARE_TIER = 4
GEM_DROP_CHANCES = {
    "epic": 0.05,
    "legendary": 0.10,
}

# Прокачка самоцвета: до уровня N - N камней и N * базу золота
GEM_UPGRADE_GOLD_BASE = 100


def gem_upgrade_cost(level: int) -> tuple[int, int]:
    """Цена прокачки самоцвета уровня level -> level + 1 (камни, золото)"""
    return level, GEM_UPGRADE_GOLD_BASE * level
