from loguru import logger

from upgrades.upgrade import Upgrade
from weapons import LaserBeamWeapon


class LaserBeamUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Лазер",
            description="Добавляет или усиливает вращающийся луч",
            image_path="assets/upgrades/laser_beam_1.png",
        )

    def apply(self, player):
        if weapon := player.weapons.get("laser_beam"):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшен до уровня {weapon.level}")
            return
        player.add_weapon(LaserBeamWeapon())

    def get_preview(self, player):
        weapon = player.weapons.get("laser_beam")
        if not weapon:
            return "Новое оружие: вращающийся лазер"
        if weapon.level >= weapon.max_level:
            return "Оружие уже на максимальном уровне"
        return (
            f"Ур. {weapon.level} -> {weapon.level + 1}, "
            f"длина {weapon.beam_length} -> {weapon.beam_length + 1}"
        )
