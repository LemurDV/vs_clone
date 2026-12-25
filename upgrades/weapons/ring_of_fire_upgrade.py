from loguru import logger

from settings import WEAPON_RING_OF_FIRE
from upgrades.upgrade import Upgrade
from weapons.ring_of_fire_weapon import RingOfFireWeapon


class RingOfFireUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение кольца пламени",
            description="Увеличивает радиус и урон кольца пламени",
            image_path="assets/upgrades/aura.png",
            weapon_name=WEAPON_RING_OF_FIRE,
            weapon_class=RingOfFireWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_RING_OF_FIRE):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшено! Урон: {weapon.damage}")
            return
        player.add_weapon(RingOfFireWeapon())
