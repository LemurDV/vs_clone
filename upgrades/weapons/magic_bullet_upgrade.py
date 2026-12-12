from loguru import logger

from settings import WEAPON_MAGIC_BULLET
from upgrades.upgrade import Upgrade
from weapons.magic_bullet_weapon import MagicBulletWeapon


class MagicBulletUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение волшебной пули",
            description="Увеличивает урон и а.спд",
            image_path="assets/upgrades/magic_bullet.png",
            weapon_name=WEAPON_MAGIC_BULLET,
            weapon_class=MagicBulletWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_MAGIC_BULLET):
            weapon.level_up()
            logger.info(
                f"{weapon.name_ui} улучшена! {weapon.damage=}, {weapon.max_projectiles=}"
            )
            return
        player.add_weapon(MagicBulletWeapon())
