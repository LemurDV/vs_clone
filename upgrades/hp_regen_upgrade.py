from loguru import logger

from upgrades.upgrade import Upgrade


class HPRegenUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Регенерация",
            description="Постепенно восстанавливает здоровье",
            image_path="assets/upgrades/hp_regen.png",
        )

    def apply(self, player):
        player.increase_hp_regeneration(1)
        logger.info("Регенерация здоровья увеличена")

    def get_preview(self, player):
        return f"Лечение раз в 5 сек: {player.hp_regen} -> {player.hp_regen + 1}"
