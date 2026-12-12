from loguru import logger

from settings import CRITICAL_DAMAGE_MULTIPLIER
from upgrades.upgrade import Upgrade


class CriticalDamageUpgrade(Upgrade):
    """Улучшение урона критических ударов"""

    def __init__(self):
        super().__init__(
            name="Свирепость",
            description="Увеличивает урон критических ударов на 10%",
            image_path="assets/upgrades/fire.png",
        )

    def apply(self, player):
        """Применение улучшения"""
        player.increase_critical_damage(CRITICAL_DAMAGE_MULTIPLIER)
        logger.info(
            f"Крит-урон усилен! Текущий множитель: {player.critical_damage}"
        )
