from dataclasses import dataclass
from typing import Type

from weapons import (
    AxeWeapon,
    KnifeWeapon,
    LaserBeamWeapon,
    LightningBallWeapon,
    MagicBulletWeapon,
    RingOfFireWeapon,
    ScytheWeapon,
)


@dataclass(frozen=True)
class StarterWeapon:
    """Стартовое оружие из общего пула: покупается золотом мета-прогрессии.

    cost == 0 - стартовое оружие по умолчанию, доступно изначально.
    """

    id: str
    name: str
    short_name: str
    weapon_class: Type
    cost: int


STARTER_WEAPONS = [
    StarterWeapon(
        id="magic_bullet",
        name="Магические пульки",
        short_name="Пульки",
        weapon_class=MagicBulletWeapon,
        cost=0,
    ),
    StarterWeapon(
        id="ring_of_fire",
        name="Кольцо пламени",
        short_name="Кольцо",
        weapon_class=RingOfFireWeapon,
        cost=150,
    ),
    StarterWeapon(
        id="axe",
        name="Топор",
        short_name="Топор",
        weapon_class=AxeWeapon,
        cost=200,
    ),
    StarterWeapon(
        id="scythe",
        name="Смертельная коса",
        short_name="Коса",
        weapon_class=ScytheWeapon,
        cost=250,
    ),
    StarterWeapon(
        id="knives",
        name="Метательные ножи",
        short_name="Ножи",
        weapon_class=KnifeWeapon,
        cost=150,
    ),
    StarterWeapon(
        id="lightning_ball",
        name="Шар молний",
        short_name="Молнии",
        weapon_class=LightningBallWeapon,
        cost=300,
    ),
    StarterWeapon(
        id="laser_beam",
        name="Лазерный луч",
        short_name="Лазер",
        weapon_class=LaserBeamWeapon,
        cost=400,
    ),
]

DEFAULT_WEAPON_ID = "magic_bullet"

# Переименования ид оружий: старые сейвы читаются под новым именем
WEAPON_ID_MIGRATIONS = {
    "aura": "ring_of_fire",  # переименовано в «Кольцо пламени»
}


def get_starter_weapon(weapon_id: str) -> StarterWeapon:
    for weapon in STARTER_WEAPONS:
        if weapon.id == weapon_id:
            return weapon
    raise KeyError(f"Неизвестное стартовое оружие: {weapon_id}")
