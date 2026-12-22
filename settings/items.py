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

# Пулы статов для аффиксов по слотам
AFFIX_POOLS = {
    "gloves": ["base_damage", "crit_chance"],
    "body": ["base_damage", "max_health"],
    "weapon": ["base_damage", "crit_chance", "crit_damage"],
    "helmet": ["cooldown", "max_health"],
    "shoulders": ["attack_size", "cooldown"],
    "bracers": ["crit_damage", "crit_chance"],
    "boots": ["speed", "max_health"],
    "legs": ["speed", "max_health"],
}

# Полное и короткое имя стата для отображения
AFFIX_STAT_NAMES = {
    "base_damage": ("Базовый урон", "урон"),
    "max_health": ("Макс. HP", "HP"),
    "crit_chance": ("Шанс крита", "крит.шанс"),
    "crit_damage": ("Крит. урон", "крит.урон"),
    "attack_size": ("Размер атак", "размер"),
    "speed": ("Скорость", "скорость"),
    "cooldown": ("Откат оружия", "откат"),
}

# Диапазоны роллов аффиксов: стат → редкость → (мин, макс).
# Проценты — дробные доли (0.01 = 1%); cooldown применяется отрицательно
AFFIX_RANGES = {
    "base_damage": {
        "white": (1, 3),
        "blue": (2, 5),
        "purple": (3, 7),
        "orange": (5, 9),
    },
    "max_health": {
        "white": (5, 10),
        "blue": (8, 15),
        "purple": (12, 25),
        "orange": (20, 35),
    },
    "crit_chance": {
        "white": (0.01, 0.02),
        "blue": (0.02, 0.03),
        "purple": (0.03, 0.04),
        "orange": (0.04, 0.06),
    },
    "crit_damage": {
        "white": (0.05, 0.10),
        "blue": (0.10, 0.15),
        "purple": (0.15, 0.20),
        "orange": (0.20, 0.30),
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
}

# Дроп предметов по тирам сложности (1 Лёгкая ... 4 Кошмар):
# чем выше сложность, тем чаще предметы и богаче редкости -
# это мотивация лезть на ступень выше
EQUIPMENT_DROP_CHANCE_BY_TIER = (0.02, 0.03, 0.04, 0.05)

# Веса редкостей для обычного дропа по тирам
NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER = (
    {"white": 90, "blue": 10},
    {"white": 65, "blue": 30, "purple": 5},
    {"white": 40, "blue": 35, "purple": 20, "orange": 5},
    {"white": 15, "blue": 30, "purple": 35, "orange": 20},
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

# Дроп с элиток по тирам: drop_key → (шанс дропа, веса редкостей).
# Шанс — вероятность, что элитка вообще уронит предмет; веса — раскладка
# редкости внутри этого шанса. На Лёгкой элиты почти не дают синего+
ELITE_ITEM_DROPS_BY_TIER = (
    {
        "rare": (0.15, {"blue": 100}),
        "epic": (0.35, {"purple": 100}),
        "legendary": (0.6, {"purple": 70, "orange": 30}),
    },
    {
        "rare": (0.15, {"blue": 100}),
        "epic": (0.35, {"purple": 70, "orange": 30}),
        "legendary": (0.6, {"orange": 60, "purple": 40}),
    },
    {
        "rare": (0.15, {"blue": 85, "purple": 15}),
        "epic": (0.35, {"purple": 70, "orange": 30}),
        "legendary": (0.6, {"orange": 60, "purple": 40}),
    },
    {
        "rare": (0.15, {"blue": 50, "purple": 50}),
        "epic": (0.35, {"purple": 50, "orange": 50}),
        "legendary": (0.6, {"orange": 80, "purple": 20}),
    },
)

# Множитель награды за забег при банкинге в мету: золото и тряпки.
# Выше сложность - быстрее мета-прогресс
TIER_REWARD_MULTIPLIERS = (1.0, 1.25, 1.5, 2.0)
