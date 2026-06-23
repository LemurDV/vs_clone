from loguru import logger

from settings import MAGIC_BULLET_MULTIPLIER_DAMAGE
from upgrades.upgrade import Upgrade
from weapons.magic_bullet_weapon import MagicBulletWeapon


class MagicBulletUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Магическая пуля",
            description="Добавляет или усиливает авто-снаряды",
            image_path="assets/upgrades/magic_bullet.png",
        )

    def apply(self, player):
        if weapon := player.weapons.get("magic_bullet"):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена до уровня {weapon.level}")
            return
        player.add_weapon(MagicBulletWeapon())

    def get_preview(self, player):
        weapon = player.weapons.get("magic_bullet")
        if not weapon:
            return "Новое оружие: самонаводящиеся пули"
        return (
            f"Ур. {weapon.level} -> {weapon.level + 1}, "
            f"урон {weapon.damage} -> {weapon.damage + MAGIC_BULLET_MULTIPLIER_DAMAGE}"
        )
