from loguru import logger

from upgrades.upgrade import Upgrade
from weapons.scythe import ScytheWeapon


class ScytheUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Коса",
            description="Добавляет или усиливает ближнюю атаку",
            image_path="assets/upgrades/scythe.png",
        )

    def apply(self, player):
        if weapon := player.weapons.get("scythe"):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена до уровня {weapon.level}")
            return
        player.add_weapon(ScytheWeapon())

    def get_preview(self, player):
        weapon = player.weapons.get("scythe")
        if not weapon:
            return "Новое оружие: круговой удар косой"
        if weapon.level >= weapon.max_level:
            return "Оружие уже на максимальном уровне"
        return (
            f"Ур. {weapon.level} -> {weapon.level + 1}, "
            f"урон {weapon.damage} -> {weapon.damage + 1}"
        )
