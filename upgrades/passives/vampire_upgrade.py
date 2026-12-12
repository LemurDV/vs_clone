from loguru import logger

from settings import VAMPIRE_MULTIPLIER
from upgrades.upgrade import Upgrade


class VampireUpgrade(Upgrade):
    """Улучшение вампиризма"""

    def __init__(self):
        super().__init__(
            name="Вампиризм",
            description="Восстанавливает 1 HP за каждого поражённого врага",
            image_path="assets/upgrades/vamp.png",
        )

    def apply(self, player):
        """Применение улучшения"""
        player.increase_vampire(VAMPIRE_MULTIPLIER)
        logger.info(f"Вампиризм усилен! Текущий: {player.vampire}")
