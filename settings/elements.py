# Элементы (самоцветы): эффекты, масштабируемые уровнем самоцвета
FIRE_MAX_LEVEL = 5

# Базовый шаг эффекта: за каждый уровень самоцвета +20% к шансу поджога
# и +20% урона оружия в тик горения
FIRE_EFFECT_STEP = 0.2


def fire_burn_chance(level: int) -> float:
    """Шанс поджога при попадании (уровень 1 - 20%, уровень 5 - 100%)"""
    return min(1.0, FIRE_EFFECT_STEP * level)


def fire_burn_damage_ratio(level: int) -> float:
    """Доля урона оружия в одном тике горения"""
    return FIRE_EFFECT_STEP * level


# Токсик: шанс отравить врага и доля урона оружия в тик яда
TOXIC_MAX_LEVEL = 5
TOXIC_CHANCE_STEP = 0.15  # шанс яда за уровень (5 ур. - 75%)
TOXIC_DAMAGE_STEP = 0.2  # доля урона оружия в тик яда


def toxic_poison_chance(level: int) -> float:
    return min(1.0, TOXIC_CHANCE_STEP * level)


def toxic_poison_damage_ratio(level: int) -> float:
    return TOXIC_DAMAGE_STEP * level


# Кровь: кровотечение при попадании + лечение за каждый удар
BLOOD_MAX_LEVEL = 5
BLOOD_CHANCE_STEP = 0.15  # шанс кровотечения за уровень (5 ур. - 75%)
BLOOD_DAMAGE_STEP = 0.25  # доля урона оружия в тик кровотечения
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


# Ветер: вихрь - отброс и урон всем врагам вокруг точки попадания
WIND_MAX_LEVEL = 5
WIND_CHANCE_STEP = 0.15  # шанс вихря за уровень (5 ур. - 75%)
WIND_RADIUS = 80  # радиус вихря, px
WIND_KNOCKBACK_DISTANCE = 50  # отброс от игрока, px
WIND_DAMAGE_RATIO = 0.2  # доля урона удара врагам в вихре


def wind_whirl_chance(level: int) -> float:
    return min(1.0, WIND_CHANCE_STEP * level)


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

# Шансы выпадения самоцветов с элиток по уровню апгрейда "Огранка"
# (индекс = уровень - 1). Редкие элитки камней не дают.
GEM_DROP_MAX_LEVEL = 5
GEM_DROP_CHANCES = {
    "epic": [0.01, 0.02, 0.03, 0.04, 0.05],
    "legendary": [0.02, 0.04, 0.06, 0.08, 0.10],
}

# Прокачка самоцвета: до уровня N - N камней и N * базу золота
GEM_UPGRADE_GOLD_BASE = 100


def gem_upgrade_cost(level: int) -> tuple[int, int]:
    """Цена прокачки самоцвета уровня level -> level + 1 (камни, золото)"""
    return level, GEM_UPGRADE_GOLD_BASE * level
