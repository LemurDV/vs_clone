from loguru import logger

from settings import EXP_BOOST_MULTIPLIER
from upgrades.upgrade import Upgrade


class ExpBoostUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Опыт",
            description="Увеличивает получаемый опыт",
            image_path="assets/upgrades/exp.png",
        )

    def apply(self, player):
        player.increase_exp_boost(EXP_BOOST_MULTIPLIER)
        logger.info("Получаемый опыт увеличен")

    def get_preview(self, player):
        return f"Множитель опыта: x{player.exp_boost:.1f} -> x{player.exp_boost + EXP_BOOST_MULTIPLIER:.1f}"
