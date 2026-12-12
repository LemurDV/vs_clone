from loguru import logger

from settings import WEAPON_AURA
from upgrades.upgrade import Upgrade
from weapons.aura_weapon import AuraWeapon


class AuraUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение ауры",
            description="Увеличивает радиус и урон ауры на 20%",
            image_path="assets/upgrades/aura.png",
            weapon_name=WEAPON_AURA,
            weapon_class=AuraWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_AURA):
            weapon.level_up()
            logger.info(f"{weapon.name_ui} улучшена! Урон: {weapon.damage}")
            return
        player.add_weapon(AuraWeapon())
