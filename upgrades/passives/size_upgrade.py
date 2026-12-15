from loguru import logger

from settings import WEAPON_SIZE_MULTIPLIER
from upgrades.upgrade import Upgrade


class SizeUpgrade(Upgrade):
    """Улучшение размера оружия: увеличивает коллизионные модели"""

    def __init__(self):
        super().__init__(
            name="Увеличение размера",
            description=f"Оружие становится больше (+{int((WEAPON_SIZE_MULTIPLIER - 1) * 100)}%): "
            "пули, аура, коса, лазер",
            image_path="assets/upgrades/size.png",
        )

    def apply(self, player):
        """Применение улучшения"""
        player.increase_weapon_size(WEAPON_SIZE_MULTIPLIER)
        logger.info(
            f"Оружие увеличено! Множитель размера: {player.size_multiplier:.2f}"
        )
