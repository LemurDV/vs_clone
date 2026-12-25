from loguru import logger

from settings import WEAPON_RAILGUN
from upgrades.upgrade import Upgrade
from weapons.railgun_weapon import RailgunWeapon


class RailgunUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение рельсотрона",
            description="Увеличивает урон и толщину луча",
            image_path="assets/upgrades/railgun.png",
            weapon_name=WEAPON_RAILGUN,
            weapon_class=RailgunWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_RAILGUN):
            weapon.level_up()
            logger.info(
                f"{weapon.name_ui} улучшен! {weapon.damage=}, "
                f"{weapon.beam_width=}"
            )
            return
        player.add_weapon(RailgunWeapon())
