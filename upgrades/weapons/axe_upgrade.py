from loguru import logger

from settings import WEAPON_AXE
from upgrades.upgrade import Upgrade
from weapons.axe_weapon import AxeWeapon


class AxeUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение топора",
            description="Увеличивает урон",
            image_path="assets/upgrades/laser_beam_2.png",
            weapon_name=WEAPON_AXE,
            weapon_class=AxeWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_AXE):
            weapon.level_up()
            logger.info(
                f"{weapon.name_ui} улучшен! {weapon.damage=}, "
                f"{weapon.max_projectiles=}"
            )
            return
        player.add_weapon(AxeWeapon())
