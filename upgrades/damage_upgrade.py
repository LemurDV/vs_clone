from upgrades.upgrade import Upgrade


class DamageUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Урон",
            description="Увеличивает базовый урон",
            image_path="assets/upgrades/damage.png",
        )

    def apply(self, player):
        player.increase_damage(1)
        print(f"Урон увеличен: {player.base_damage}")

    def get_preview(self, player):
        return f"Базовый урон: {player.base_damage} -> {player.base_damage + 1}"
