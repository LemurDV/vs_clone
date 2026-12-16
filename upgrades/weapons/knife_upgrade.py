from loguru import logger

from settings import WEAPON_KNIVES
from upgrades.upgrade import Upgrade
from weapons.knife_weapon import KnifeWeapon


class KnifeUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение ножей",
            description="Увеличивает урон",
            image_path="assets/upgrades/bleed.png",  # временная иконка
            weapon_name=WEAPON_KNIVES,
            weapon_class=KnifeWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_KNIVES):
            weapon.level_up()
            logger.info(
                f"{weapon.name_ui} улучшены! {weapon.damage=}, "
                f"{weapon.max_projectiles=}"
            )
            return
        player.add_weapon(KnifeWeapon())
