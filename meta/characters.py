from dataclasses import dataclass
from typing import Type

from weapons import (
    AuraWeapon,
    AxeWeapon,
    LightningBallWeapon,
    MagicBulletWeapon,
    ScytheWeapon,
)


@dataclass(frozen=True)
class Character:
    """Играбельный персонаж: определяет стартовое оружие"""

    id: str
    name: str
    description: str
    weapon_class: Type


CHARACTERS = [
    Character(
        id="wizard",
        name="Маг",
        description="Стартовое оружие: Магическая пуля",
        weapon_class=MagicBulletWeapon,
    ),
    Character(
        id="priest",
        name="Жрица света",
        description="Стартовое оружие: Аура",
        weapon_class=AuraWeapon,
    ),
    Character(
        id="reaper",
        name="Жнец",
        description="Стартовое оружие: Смертельная коса",
        weapon_class=ScytheWeapon,
    ),
    Character(
        id="stormcaller",
        name="Громозвон",
        description="Стартовое оружие: Шар молний",
        weapon_class=LightningBallWeapon,
    ),
    Character(
        id="berserker",
        name="Берсерк",
        description="Стартовое оружие: Метательный топор",
        weapon_class=AxeWeapon,
    ),
]
