from loguru import logger

from settings import WEAPON_FROST_AURA
from upgrades.upgrade import Upgrade
from weapons.frost_aura_weapon import FrostAuraWeapon


class FrostAuraUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение позёмки",
            description="Увеличивает радиус поля, урон и число зон",
            image_path="assets/upgrades/frost_aura.png",
            weapon_name=WEAPON_FROST_AURA,
            weapon_class=FrostAuraWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_FROST_AURA):
            weapon.level_up()
            logger.info(
                f"{weapon.name_ui} улучшена! {weapon.damage=}, "
                f"{weapon.slow_radius=}"
            )
            return
        player.add_weapon(FrostAuraWeapon())
