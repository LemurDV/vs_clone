from loguru import logger

from settings import WEAPON_LIGHTNING_BALL
from upgrades.upgrade import Upgrade
from weapons.lightning_ball_weapon import LightningBallWeapon


class LightningBallUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение шаровой молнии",
            description="Увеличивает урон",
            image_path="assets/upgrades/ene_ball.png",
            weapon_name=WEAPON_LIGHTNING_BALL,
            weapon_class=LightningBallWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_LIGHTNING_BALL):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена! Урон: {weapon.damage}")
            return
        player.add_weapon(LightningBallWeapon())
