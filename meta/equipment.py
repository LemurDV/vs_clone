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
    EquipmentSlot(id="shoulders", name="Плечи", short_name="Плечи"),
    EquipmentSlot(id="bracers", name="Наручи", short_name="Наручи"),
    EquipmentSlot(id="helmet", name="Шлем", short_name="Шлем"),
    EquipmentSlot(id="boots", name="Обувь", short_name="Обувь"),
    EquipmentSlot(id="legs", name="Поножи", short_name="Поножи"),
]

EQUIPMENT_SLOT_IDS = {slot.id for slot in EQUIPMENT_SLOTS}

# Слоты манекена D3 без предметов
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
    "scraps_common": ArmorMaterial(
        id="scraps_common",
        name="Белые тряпки",
        short_name="белых",
        color=(230, 230, 230),
    ),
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
