from loguru import logger

from settings import AURA_MULTIPLIER_DAMAGE, AURA_MULTIPLIER_RADIUS
from upgrades.upgrade import Upgrade
from weapons.aura_weapon import AuraWeapon


class AuraUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Аура",
            description="Добавляет или усиливает урон вокруг героя",
            image_path="assets/upgrades/aura.png",
        )

    def apply(self, player):
        if weapon := player.weapons.get("aura"):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена до уровня {weapon.level}")
            return
        player.add_weapon(AuraWeapon())

    def get_preview(self, player):
        weapon = player.weapons.get("aura")
        if not weapon:
            return "Новое оружие: постоянная зона урона"
        return (
            f"Урон {weapon.damage} -> {weapon.damage + AURA_MULTIPLIER_DAMAGE}, "
            f"радиус {weapon.radius} -> {weapon.radius + AURA_MULTIPLIER_RADIUS}"
        )
