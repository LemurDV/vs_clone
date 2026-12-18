from loguru import logger

from settings import PASSIVE_COOLDOWN_REDUCTION
from upgrades.upgrade import Upgrade


class CooldownUpgrade(Upgrade):
    """Скорострельность: снижает кулдаун всех оружий игрока"""

    def __init__(self):
        super().__init__(
            name="Скорострельность",
            description=(
                f"Откат всего оружия меньше на "
                f"{int(PASSIVE_COOLDOWN_REDUCTION * 100)}% "
                "(ножи, пули, молнии, аура, лазер...)"
            ),
            image_path="assets/upgrades/cooldown.png",
        )

    def apply(self, player):
        player.cooldown_multiplier -= PASSIVE_COOLDOWN_REDUCTION
        logger.info(
            "Кулдауны снижены! Множитель отката: "
            f"{player.cooldown_multiplier:.2f}"
        )
