from loguru import logger

from settings import WEAPON_SCYTHE
from upgrades.upgrade import Upgrade
from weapons.scythe import ScytheWeapon


class ScytheUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение косы",
            description="Увеличивает урон",
            image_path="assets/upgrades/scythe.png",
            weapon_name=WEAPON_SCYTHE,
            weapon_class=ScytheWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_SCYTHE):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена! Урон: {weapon.damage}")
            return
        player.add_weapon(ScytheWeapon())
