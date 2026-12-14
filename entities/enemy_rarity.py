from dataclasses import dataclass
from enum import Enum


class Rarity(Enum):
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"


@dataclass(frozen=True)
class RarityProfile:
    """Модификаторы элитного врага данной редкости.

    drop_key - ключ в таблице дропа LootSystem (задел под будущий лут).
    """

    title: str
    color: tuple
    health_multiplier: float
    damage_multiplier: float
    experience_multiplier: float
    affix_count: int
    aura_radius: int
    weight: int
    drop_key: str


ELITE_RARITIES: dict[Rarity, RarityProfile] = {
    Rarity.RARE: RarityProfile(
        title="Редкий враг",
        color=(60, 140, 255),
        health_multiplier=3.5,
        damage_multiplier=1.8,
        experience_multiplier=5.0,
        affix_count=1,
        aura_radius=40,
        weight=70,
        drop_key="rare",
    ),
    Rarity.EPIC: RarityProfile(
        title="Эпический враг",
        color=(170, 0, 255),
        health_multiplier=7.0,
        damage_multiplier=2.3,
        experience_multiplier=15.0,
        affix_count=2,
        aura_radius=55,
        weight=25,
        drop_key="epic",
    ),
    Rarity.LEGENDARY: RarityProfile(
        title="Легендарный враг",
        color=(255, 215, 0),
        health_multiplier=14.0,
        damage_multiplier=3.0,
        experience_multiplier=40.0,
        affix_count=3,
        aura_radius=70,
        weight=5,
        drop_key="legendary",
    ),
}

ELITE_RARITY_LIST = list(ELITE_RARITIES)
ELITE_RARITY_WEIGHTS = [profile.weight for profile in ELITE_RARITIES.values()]
