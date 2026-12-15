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


# Самоцветы: пока существует только огненный камень
GEM_FIRE = "fire"
GEM_IDS = {GEM_FIRE}

# Спрайты самоцветов для лута и UI
GEM_SPRITES = {
    GEM_FIRE: "assets/elements/fire.png",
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
