from dataclasses import dataclass


@dataclass(frozen=True)
class ItemRarity:
    """Редкость предмета экипировки"""

    id: str
    name: str
    color: tuple
    affix_count: int


# Редкости предметов: у более редких больше аффиксов
ITEM_RARITIES = [
    ItemRarity(id="white", name="Белый", color=(230, 230, 230), affix_count=1),
    ItemRarity(id="blue", name="Синий", color=(60, 140, 255), affix_count=2),
    ItemRarity(id="purple", name="Фиолетовый", color=(170, 0, 255), affix_count=3),
    ItemRarity(id="orange", name="Оранжевый", color=(255, 165, 0), affix_count=4),
]

ITEM_RARITY_IDS = {rarity.id for rarity in ITEM_RARITIES}

# Пулы статов для аффиксов по слотам: атака - в оружейных слотах,
# живучесть/мобильность - в броневых
AFFIX_POOLS = {
    "weapon": ["base_damage", "crit_chance", "crit_damage", "attack_size"],
    "gloves": ["base_damage", "crit_chance", "crit_damage"],
    "bracers": ["crit_chance", "crit_damage", "attack_size", "vampire"],
    "helmet": ["cooldown", "max_health", "crit_chance", "hp_regen"],
    "shoulders": ["attack_size", "max_health", "cooldown"],
    "body": ["max_health", "hp_regen", "exp_gain"],
    "legs": ["max_health", "speed", "hp_regen"],
    "boots": ["max_health", "speed", "magnet", "coin_luck"],
}

# Полное и короткое имя стата для отображения
AFFIX_STAT_NAMES = {
    "base_damage": ("Базовый урон", "урон"),
    "max_health": ("Макс. HP", "HP"),
    "crit_chance": ("Крит шанс", "К.Ш"),
    "crit_damage": ("Крит урон", "К.У"),
    "attack_size": ("Размер атак", "размер"),
    "speed": ("Скорость", "скорость"),
    "cooldown": ("Откат оружия", "откат"),
    "hp_regen": ("Регенерация HP", "реген"),
    "vampire": ("Вампиризм", "вампир"),
    "magnet": ("Радиус магнита", "магнит"),
    "exp_gain": ("Бонус опыта", "опыт"),
    "coin_luck": ("Шанс монет", "монеты"),
}

# Порядок статов для отображения: урон и криты впереди,
# живучесть/мобильность и утилитарные - после
STAT_ORDER = [
    "base_damage",
    "crit_chance",
    "crit_damage",
    "vampire",
    "max_health",
    "attack_size",
    "speed",
    "cooldown",
    "hp_regen",
    "magnet",
    "exp_gain",
    "coin_luck",
]

# Диапазоны роллов аффиксов: стат → редкость → (мин, макс).
# Проценты — дробные доли (0.01 = 1%); cooldown применяется отрицательно.
# Криты сведены к цели: средний оранжевый сет ≈ 48% КШ / 96% КУ (1:2)
AFFIX_RANGES = {
    "base_damage": {
        "white": (1, 3),
        "blue": (2, 5),
        "purple": (3, 7),
        "orange": (6, 9),
    },
    "max_health": {
        "white": (5, 10),
        "blue": (8, 15),
        "purple": (12, 25),
        "orange": (20, 35),
    },
    "crit_chance": {
        "white": (0.02, 0.03),
        "blue": (0.04, 0.06),
        "purple": (0.06, 0.09),
        "orange": (0.10, 0.14),
    },
    "crit_damage": {
        "white": (0.05, 0.10),
        "blue": (0.10, 0.15),
        "purple": (0.15, 0.20),
        "orange": (0.24, 0.40),
    },
    "attack_size": {
        "white": (0.02, 0.04),
        "blue": (0.04, 0.06),
        "purple": (0.06, 0.09),
        "orange": (0.09, 0.12),
    },
    "cooldown": {
        "white": (0.02, 0.04),
        "blue": (0.04, 0.06),
        "purple": (0.06, 0.09),
        "orange": (0.09, 0.12),
    },
    "speed": {
        "white": (0.05, 0.1),
        "blue": (0.1, 0.15),
        "purple": (0.15, 0.2),
        "orange": (0.2, 0.3),
    },
    "hp_regen": {
        "white": (1, 1),
        "blue": (1, 2),
        "purple": (2, 3),
        "orange": (2, 4),
    },
    "vampire": {
        "white": (1, 1),
        "blue": (1, 2),
        "purple": (1, 2),
        "orange": (2, 2),
    },
    "magnet": {
        "white": (3, 5),
        "blue": (5, 10),
        "purple": (8, 15),
        "orange": (12, 20),
    },
    "exp_gain": {
        "white": (0.02, 0.04),
        "blue": (0.04, 0.06),
        "purple": (0.06, 0.09),
        "orange": (0.09, 0.12),
    },
    "coin_luck": {
        "white": (0.02, 0.04),
        "blue": (0.04, 0.06),
        "purple": (0.06, 0.09),
        "orange": (0.09, 0.12),
    },
}

# Дроп предметов по тирам сложности (1 Лёгкая ... 4 Кошмар):
# чем выше сложность, тем чаще предметы и богаче редкости -
# это мотивация лезть на ступень выше
EQUIPMENT_DROP_CHANCE_BY_TIER = (0.02, 0.03, 0.04, 0.05)

# Веса редкостей для обычного дропа по тирам (фиолетовые/оранжевые
# намеренно занижены: иначе эпик и легендарки сыпятся слишком часто)
NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER = (
    {"white": 90, "blue": 10},
    {"white": 65, "blue": 33, "purple": 2},
    {"white": 40, "blue": 35, "purple": 10, "orange": 2},
    {"white": 15, "blue": 30, "purple": 18, "orange": 8},
)

# Награда за разбор предмета из пула: редкость → (материал, количество).
# Цвет тряпок совпадает с редкостью предмета; значения настраиваются
SALVAGE_REWARDS = {
    "white": ("scraps_common", 1),
    "blue": ("scraps_rare", 2),
    "purple": ("scraps_epic", 2),
    "orange": ("scraps_legendary", 2),
}

# Цена реролла аффиксов предмета: редкость → (материал, количество).
# Материал - тряпки того же цвета, что и редкость предмета
REROLL_COST = {
    "white": ("scraps_common", 2),
    "blue": ("scraps_rare", 3),
    "purple": ("scraps_epic", 4),
    "orange": ("scraps_legendary", 5),
}

# Синтез тряпок (D3-куб): 5 нижних → 1 верхняя по цепочке качеств.
# RATE - сколько нижних тряпок за один обмен; CHAIN - словарь
# «нижний материал → верхний», вершина цепочки (легендарные тряпки)
# ни во что не конвертируется
MATERIAL_SYNTHESIS_RATE = 5
MATERIAL_SYNTHESIS_CHAIN = {
    "scraps_common": "scraps_rare",
    "scraps_rare": "scraps_epic",
    "scraps_epic": "scraps_legendary",
}

# Дроп с элиток по тирам: drop_key → (шанс дропа, веса редкостей).
# Шанс — вероятность, что элитка вообще уронит предмет; веса — раскладка
# редкости внутри этого шанса. На Лёгкой элиты почти не дают синего+
ELITE_ITEM_DROPS_BY_TIER = (
    {
        "rare": (0.15, {"blue": 100}),
        "epic": (0.35, {"purple": 100}),
        "legendary": (0.6, {"purple": 85, "orange": 15}),
    },
    {
        "rare": (0.15, {"blue": 100}),
        "epic": (0.35, {"purple": 85, "orange": 15}),
        "legendary": (0.6, {"orange": 45, "purple": 55}),
    },
    {
        "rare": (0.15, {"blue": 85, "purple": 15}),
        "epic": (0.35, {"purple": 85, "orange": 15}),
        "legendary": (0.6, {"orange": 45, "purple": 55}),
    },
    {
        "rare": (0.15, {"blue": 50, "purple": 50}),
        "epic": (0.35, {"purple": 70, "orange": 30}),
        "legendary": (0.6, {"orange": 60, "purple": 40}),
    },
)

# Множитель награды за забег при банкинге в мету: золото и тряпки.
# Выше сложность - быстрее мета-прогресс
TIER_REWARD_MULTIPLIERS = (1.0, 1.25, 1.5, 2.0)


# --- Уровни Кошмара: экстраполяция таблиц за тир 4 ---
# (план 2026-12-28-nightmare-levels; наклон берётся с двух последних
# точек каждой таблицы - для четырёх тиров это наклон 3->4)


def _extrapolate_number(values, tier: int) -> float:
    """Линейная экстраполяция числового ряда за пределы таблицы"""
    if tier <= len(values):
        return values[tier - 1]
    levels = tier - len(values)
    slope = values[-1] - values[-2]
    return values[-1] + slope * levels


def _extrapolate_weights(tables: tuple[dict, ...], tier: int) -> dict:
    """Веса редкостей для тира: экстраполяция каждого веса, кламп >= 0"""
    if tier <= len(tables):
        return tables[tier - 1]
    base, prev = tables[-1], tables[-2]
    levels = tier - len(tables)
    return {
        key: max(
            0, value + (value - prev.get(key, 0)) * levels
        )
        for key, value in base.items()
    }


def equipment_drop_for_tier(tier: int) -> tuple[float, dict]:
    """Шанс и веса редкостей дропа с обычного моба для тира"""
    return (
        _extrapolate_number(EQUIPMENT_DROP_CHANCE_BY_TIER, tier),
        _extrapolate_weights(NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER, tier),
    )


def elite_drops_for_tier(tier: int) -> dict:
    """Таблица дропа элиток для тира (с экстраполяцией за тир 4).

    Экстраполируются шанс дропа и веса редкостей каждого drop_key;
    веса не уходят в минус. Сумма весов дрейфует - выбор взвешенный.
    """
    tables = ELITE_ITEM_DROPS_BY_TIER
    if tier <= len(tables):
        return tables[tier - 1]
    base, prev = tables[-1], tables[-2]
    levels = tier - len(tables)
    result = {}
    for key, (chance, weights) in base.items():
        prev_chance, prev_weights = prev[key]
        new_chance = max(0.0, chance + (chance - prev_chance) * levels)
        new_weights = {
            rarity: max(0, value + (value - prev_weights.get(rarity, 0)) * levels)
            for rarity, value in weights.items()
        }
        result[key] = (new_chance, new_weights)
    return result


def tier_reward_multiplier(tier: int) -> float:
    """Множитель награды за забег для тира (+0.5 за уровень Кошмара)"""
    return _extrapolate_number(TIER_REWARD_MULTIPLIERS, tier)
