from loguru import logger

from upgrades.upgrade import Upgrade


class DamageUpgrade(Upgrade):
    """Улучшение урона"""

    def __init__(self):
        super().__init__(
            name="Усиление урона",
            description="Увеличивает базовый урон на 1",
            image_path="assets/upgrades/damage.png",
        )

    def apply(self, player):
        """Применение улучшения"""
        player.increase_damage(1)
        logger.info(f"Урон увеличен! Базовый урон: {player.base_damage}")
