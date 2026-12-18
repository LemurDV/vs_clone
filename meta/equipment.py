from dataclasses import dataclass

from settings.equipment import (
    EQUIPMENT_PER_LEVEL,
    LEVELS_PER_TIER,
    TIER_MATERIALS,
    UPGRADE_GOLD_BASE,
)


@dataclass(frozen=True)
class EquipmentSlot:
    """Слот экипировки героя"""

    id: str
    name: str
    short_name: str


EQUIPMENT_SLOTS = [
    EquipmentSlot(id="body", name="Нагрудник", short_name="Тело"),
    EquipmentSlot(id="gloves", name="Перчатки", short_name="Перчатки"),
    EquipmentSlot(id="weapon", name="Оружие", short_name="Оружие"),
    EquipmentSlot(id="shoulders", name="Плечи", short_name="Плечи"),
    EquipmentSlot(id="bracers", name="Наручи", short_name="Наручи"),
    EquipmentSlot(id="helmet", name="Шлем", short_name="Шлем"),
    EquipmentSlot(id="boots", name="Обувь", short_name="Обувь"),
    EquipmentSlot(id="legs", name="Поножи", short_name="Поножи"),
]

EQUIPMENT_SLOT_IDS = {slot.id for slot in EQUIPMENT_SLOTS}

# Слоты с манекена D3, прокачка которых ещё не реализована
NOT_IMPLEMENTED_SLOTS = []


@dataclass(frozen=True)
class ArmorMaterial:
    """Ресурс прокачки экипировки: качество совпадает с редкостью элитки"""

    id: str
    name: str
    short_name: str
    color: tuple


# Ресурсы прокачки по качеству: редкие элитки - синие тряпки и т.д.
ARMOR_MATERIALS = {
    "scraps_rare": ArmorMaterial(
        id="scraps_rare",
        name="Синие тряпки",
        short_name="синих",
        color=(60, 140, 255),
    ),
    "scraps_epic": ArmorMaterial(
        id="scraps_epic",
        name="Фиолетовые тряпки",
        short_name="фиолетовых",
        color=(170, 0, 255),
    ),
    "scraps_legendary": ArmorMaterial(
        id="scraps_legendary",
        name="Легендарные тряпки",
        short_name="оранжевых",
        color=(255, 165, 0),
    ),
}

# Ключ = RarityProfile.drop_key элитки (rare/epic/legendary)
RARITY_MATERIALS = {
    "rare": "scraps_rare",
    "epic": "scraps_epic",
    "legendary": "scraps_legendary",
}


@dataclass(frozen=True)
class EquipmentTier:
    """Качество экипировки: белое -> синее -> фиолетовое -> оранжевое"""

    name: str
    color: tuple


EQUIPMENT_TIERS = [
    EquipmentTier(name="Белый", color=(230, 230, 230)),
    EquipmentTier(name="Синий", color=(60, 140, 255)),
    EquipmentTier(name="Фиолетовый", color=(170, 0, 255)),
    EquipmentTier(name="Оранжевый", color=(255, 165, 0)),
]

# Прокачка внутри тира: с белого до синего нужно проточить
# LEVELS_PER_TIER раз (стоимость и материалы - в settings/equipment.py)
MAX_EQUIPMENT_LEVEL = LEVELS_PER_TIER * (len(EQUIPMENT_TIERS) - 1)


def upgrade_cost(level: int) -> tuple[str, int, int]:
    """Цена проката уровня level -> level + 1.

    Возвращает (material_id, количество кусков, количество золота).
    """
    step_in_tier = level % LEVELS_PER_TIER + 1
    tier_index = min(level // LEVELS_PER_TIER, len(TIER_MATERIALS) - 1)
    material_id = TIER_MATERIALS[tier_index]
    gold = UPGRADE_GOLD_BASE * step_in_tier
    return material_id, step_in_tier, gold


def tier_for_level(level: int) -> EquipmentTier:
    """Качество предмета на уровне level (0 - белый старт)"""
    tier_index = min(level // LEVELS_PER_TIER, len(EQUIPMENT_TIERS) - 1)
    return EQUIPMENT_TIERS[tier_index]


# Бонусы за уровень прокачки слота: цифры в settings/equipment.py,
# здесь - человеческие названия (полное и короткое для кубика) и единицы
EQUIPMENT_STATS = {
    "body": {
        "name": "Макс. HP",
        "short": "HP",
        "per_level": EQUIPMENT_PER_LEVEL["body"],
        "unit": "points",
    },
    "gloves": {
        "name": "Шанс крита",
        "short": "крит.шанс",
        "per_level": EQUIPMENT_PER_LEVEL["gloves"],
        "unit": "percent",
    },
    "weapon": {
        "name": "Базовый урон",
        "short": "урон",
        "per_level": EQUIPMENT_PER_LEVEL["weapon"],
        "unit": "points",
    },
    "shoulders": {
        "name": "Размер атак",
        "short": "размер",
        "per_level": EQUIPMENT_PER_LEVEL["shoulders"],
        "unit": "percent",
    },
    "bracers": {
        "name": "Крит. урон",
        "short": "крит.урон",
        "per_level": EQUIPMENT_PER_LEVEL["bracers"],
        "unit": "percent",
    },
    "helmet": {
        "name": "Откат оружия",
        "short": "откат",
        "per_level": EQUIPMENT_PER_LEVEL["helmet"],
        "unit": "percent",
    },
    "boots": {
        "name": "Скорость",
        "short": "скорость",
        "per_level": EQUIPMENT_PER_LEVEL["boots"],
        "unit": "points",
    },
    "legs": {
        "name": "Снаряды",
        "short": "снаряды",
        "per_level": EQUIPMENT_PER_LEVEL["legs"],
        "unit": "projectiles",
    },
}
