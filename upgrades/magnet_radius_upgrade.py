from loguru import logger

from settings import MAGNET_RADIUS_MULTIPLIER
from upgrades.upgrade import Upgrade


class MagnetRadiusUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Магнит",
            description="Увеличивает радиус сбора предметов",
            image_path="assets/upgrades/magnet_radius.png",
        )

    def apply(self, player):
        player.increase_magnet_radius(MAGNET_RADIUS_MULTIPLIER)
        logger.info("Радиус сбора увеличен")

    def get_preview(self, player):
        return (
            f"Радиус сбора: {player.magnet_radius} -> "
            f"{player.magnet_radius + MAGNET_RADIUS_MULTIPLIER}"
        )
