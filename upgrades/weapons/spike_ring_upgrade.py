from loguru import logger

from settings import WEAPON_SPIKE_RING
from upgrades.upgrade import Upgrade
from weapons.spike_ring_weapon import SpikeRingWeapon


class SpikeRingUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Улучшение шипастого кольца",
            description="Добавляет шип и увеличивает урон",
            image_path="assets/upgrades/spike_ring.png",
            weapon_name=WEAPON_SPIKE_RING,
            weapon_class=SpikeRingWeapon,
        )

    def apply(self, player):
        if weapon := player.weapons.get(WEAPON_SPIKE_RING):
            weapon.level_up()
            logger.info(
                f"{weapon.name_ui} улучшено! {weapon.damage=}, "
                f"{weapon.spike_count=}"
            )
            return
        player.add_weapon(SpikeRingWeapon())
