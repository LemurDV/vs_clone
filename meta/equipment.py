from dataclasses import dataclass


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
]

EQUIPMENT_SLOT_IDS = {slot.id for slot in EQUIPMENT_SLOTS}

# Слоты с манекена D3, прокачка которых ещё не реализована
NOT_IMPLEMENTED_SLOTS = [
    EquipmentSlot(id="helmet", name="Шлем", short_name="Шлем"),
    EquipmentSlot(id="shoulders", name="Плечи", short_name="Плечи"),
    EquipmentSlot(id="bracers", name="Наручи", short_name="Наручи"),
    EquipmentSlot(id="legs", name="Поножи", short_name="Поножи"),
    EquipmentSlot(id="boots", name="Обувь", short_name="Обувь"),
]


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

# Прокачка внутри тира: с белого до синего нужно проточить 5 раз,
# стоимость внутри тира: 1, 2, 3, 4, 5 кусков (и так же золото)
LEVELS_PER_TIER = 5
MAX_EQUIPMENT_LEVEL = LEVELS_PER_TIER * (len(EQUIPMENT_TIERS) - 1)

# Материал, которым качается предмет уровня level (0-based):
# уровни 0-4 - синие куски, 5-9 - фиолетовые, 10-14 - оранжевые
TIER_MATERIALS = [
    "scraps_rare",
    "scraps_epic",
    "scraps_legendary",
]

# Золото за прокат: та же кривая, что у кусков, умноженная на базу
UPGRADE_GOLD_BASE = 50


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


# Бонусы за уровень прокачки слота
EQUIPMENT_STATS = {
    "body": {"name": "Макс. HP", "per_level": 2},
    "gloves": {"name": "Шанс крита", "per_level": 0.01},
    "weapon": {"name": "Базовый урон", "per_level": 1},
}
