import random

from loguru import logger

from settings import MAX_PASSIVES, MAX_WEAPONS
from upgrades.passives import (
    CooldownUpgrade,
    CriticalChanceUpgrade,
    CriticalDamageUpgrade,
    DamageUpgrade,
    ExpBoostUpgrade,
    HealthUpgrade,
    HPRegenUpgrade,
    MagnetRadiusUpgrade,
    ProjectileUpgrade,
    SizeUpgrade,
    SpeedUpgrade,
    VampireUpgrade,
)
from upgrades.passives.coin_upgrade import CoinUpgrade
from upgrades.weapons import (
    AxeUpgrade,
    FrostAuraUpgrade,
    KnifeUpgrade,
    LaserBeamUpgrade,
    LightningBallUpgrade,
    MagicBulletUpgrade,
    RailgunUpgrade,
    RingOfFireUpgrade,
    ScytheUpgrade,
    SpikeRingUpgrade,
)


class UpgradeManager:
    def __init__(self):
        self.all_upgrades = []
        self.initialize_upgrades()

    def initialize_upgrades(self):
        self.all_upgrades.extend(
            [
                MagicBulletUpgrade(),
                RingOfFireUpgrade(),
                LightningBallUpgrade(),
                LaserBeamUpgrade(),
                ScytheUpgrade(),
                AxeUpgrade(),
                KnifeUpgrade(),
                SpikeRingUpgrade(),
                FrostAuraUpgrade(),
                RailgunUpgrade(),
                DamageUpgrade(),
                HealthUpgrade(),
                MagnetRadiusUpgrade(),
                ExpBoostUpgrade(),
                HPRegenUpgrade(),
                SpeedUpgrade(),
                CriticalChanceUpgrade(),
                CriticalDamageUpgrade(),
                VampireUpgrade(),
                SizeUpgrade(),
                CooldownUpgrade(),
                ProjectileUpgrade(),
            ]
        )

    def get_random_upgrades(self, count=3, player=None):
        available = (
            self.available_upgrades(player)
            if player
            else self.all_upgrades.copy()
        )
        selected = []

        while len(selected) < count and available:
            upgrade = random.choice(available)
            available.remove(upgrade)
            selected.append(upgrade)

        return selected

    def available_upgrades(self, player):
        """Пул доступных улучшений с учётом слотов и максимальных уровней.

        Пока слоты свободны - рандом из всего. Когда слоты заполнены -
        только улучшения уже имеющегося (не макснутого). Когда всё
        прокачано до максимума - особое улучшение монет.
        """
        available = []
        owned_weapons = player.weapons
        owned_passives = {
            type(upgrade)
            for upgrade in player.upgrades
            if upgrade.weapon_name is None
        }

        for upgrade in self.all_upgrades:
            if upgrade.weapon_name:
                weapon = owned_weapons.get(upgrade.weapon_name)
                if weapon is None:
                    if len(owned_weapons) < MAX_WEAPONS:
                        available.append(upgrade)
                elif weapon.level < weapon.max_level:
                    available.append(upgrade)
            else:
                level = sum(
                    1
                    for owned in player.upgrades
                    if type(owned) is type(upgrade)
                )
                if level == 0:
                    if len(owned_passives) < MAX_PASSIVES:
                        available.append(upgrade)
                elif level < upgrade.max_level:
                    available.append(upgrade)

        logger.trace(f"Пул улучшений: {[u.name for u in available]}")

        if not available:
            # Всё прокачано до максимума - особый повторяемый дроп
            available = [CoinUpgrade()]

        return available

    def add_new_upgrade(self, upgrade):
        self.all_upgrades.append(upgrade)
