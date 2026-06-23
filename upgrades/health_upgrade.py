from upgrades.upgrade import Upgrade


class HealthUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Здоровье",
            description="Увеличивает максимум здоровья и лечит",
            image_path="assets/upgrades/health.png",
        )

    def apply(self, player):
        player.max_health += 20
        player.health = player.max_health
        print(f"Максимальное здоровье: {player.max_health}")

    def get_preview(self, player):
        return f"Здоровье: {player.max_health} -> {player.max_health + 20}"
