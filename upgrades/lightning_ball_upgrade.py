from loguru import logger

from settings import LIGHTNING_BALL_MULTIPLIER_DAMAGE
from upgrades.upgrade import Upgrade
from weapons.lightning_ball_weapon import LightningBallWeapon


class LightningBallUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Шар молний",
            description="Добавляет или усиливает цепную молнию",
            image_path="assets/upgrades/ene_ball.png",
        )

    def apply(self, player):
        if weapon := player.weapons.get("lightning_ball"):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшен до уровня {weapon.level}")
            return
        player.add_weapon(LightningBallWeapon())

    def get_preview(self, player):
        weapon = player.weapons.get("lightning_ball")
        if not weapon:
            return "Новое оружие: прыгающая молния"
        return (
            f"Ур. {weapon.level} -> {weapon.level + 1}, "
            f"урон {weapon.damage} -> {weapon.damage + LIGHTNING_BALL_MULTIPLIER_DAMAGE}"
        )
