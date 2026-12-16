from loguru import logger

from settings import PASSIVE_BONUS_PROJECTILE
from upgrades.upgrade import Upgrade


class ProjectileUpgrade(Upgrade):
    """Боезапас: +1 снаряд всем снарядным оружиям (кроме ауры)"""

    def __init__(self):
        super().__init__(
            name="Боезапас",
            description="+1 снаряд всем снарядным оружиям "
            "(ножи, топоры, пули, молнии, лазер)",
            image_path="assets/upgrades/ammo.png",
            max_level=2,
        )

    def apply(self, player):
        player.bonus_projectiles += PASSIVE_BONUS_PROJECTILE
        logger.info(
            f"Боезапас увеличен! Бонусных снарядов: {player.bonus_projectiles}"
        )
