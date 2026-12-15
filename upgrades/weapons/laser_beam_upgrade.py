from loguru import logger

from settings import WEAPON_LASER_BEAM
from upgrades.upgrade import Upgrade
from weapons import LaserBeamWeapon


class LaserBeamUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение лазерного луча",
            description="Увеличивает урон",
            image_path="assets/upgrades/laser_beam_1.png",
            weapon_name=WEAPON_LASER_BEAM,
            weapon_class=LaserBeamWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_LASER_BEAM):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена! Урон: {weapon.damage}")
            return
        player.add_weapon(LaserBeamWeapon())
