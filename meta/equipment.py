from dataclasses import dataclass


@dataclass(frozen=True)
class ArmorSlot:
    """Слот экипировки героя (задел под прокачку брони)"""

    id: str
    name: str


ARMOR_SLOTS = [
    ArmorSlot(id="helmet", name="Шлем"),
    ArmorSlot(id="body", name="Тело"),
    ArmorSlot(id="boots", name="Ботинки"),
]


@dataclass(frozen=True)
class ArmorMaterial:
    """Ресурс прокачки брони: качество совпадает с редкостью элитки"""

    id: str
    name: str
    color: tuple


# Ресурсы прокачки брони по качеству: редкие элитки - синие тряпки и т.д.
ARMOR_MATERIALS = {
    "scraps_rare": ArmorMaterial(
        id="scraps_rare", name="Синие тряпки", color=(60, 140, 255)
    ),
    "scraps_epic": ArmorMaterial(
        id="scraps_epic", name="Эпические тряпки", color=(170, 0, 255)
    ),
    "scraps_legendary": ArmorMaterial(
        id="scraps_legendary",
        name="Легендарные тряпки",
        color=(255, 215, 0),
    ),
}

# Ключ = RarityProfile.drop_key элитки (rare/epic/legendary)
RARITY_MATERIALS = {
    "rare": "scraps_rare",
    "epic": "scraps_epic",
    "legendary": "scraps_legendary",
}
