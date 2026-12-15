from loguru import logger

from upgrades.upgrade import Upgrade


class CoinUpgrade(Upgrade):
    """Особое улучшение: выпадает, когда всё остальное прокачано до максимума"""

    def __init__(self):
        super().__init__(
            name="Золотая лихорадка",
            description="Враги роняют в 2 раза больше монет",
            image_path="assets/items/gold_coin.jpg",
        )

    def apply(self, player):
        """Применение улучшения"""
        player.increase_coin_multiplier(2.0)
        logger.info(
            f"Золотая лихорадка! Множитель монет: {player.coin_multiplier}"
        )
