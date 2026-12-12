from loguru import logger

from settings import CRITICAL_CHANCE_MULTIPLIER
from upgrades.upgrade import Upgrade


class CriticalChanceUpgrade(Upgrade):
    """Улучшение шанса критического удара"""

    def __init__(self):
        super().__init__(
            name="Острое зрение",
            description="Увеличивает шанс критического удара на 5%",
            image_path="assets/upgrades/bleed.png",
        )

    def apply(self, player):
        """Применение улучшения"""
        player.increase_critical_chance(CRITICAL_CHANCE_MULTIPLIER)
        logger.info(
            f"Шанс крита увеличен! Текущий шанс: {player.critical_chance}"
        )
