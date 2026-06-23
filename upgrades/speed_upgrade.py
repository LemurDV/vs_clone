from upgrades.upgrade import Upgrade


class SpeedUpgrade(Upgrade):
    def __init__(self):
        super().__init__(
            name="Скорость",
            description="Увеличивает скорость передвижения",
            image_path="assets/upgrades/speed.png",
        )

    def apply(self, player):
        player.speed *= 1.2
        print(f"Скорость: {player.speed:.1f}")

    def get_preview(self, player):
        return f"Скорость: {player.speed:.1f} -> {player.speed * 1.2:.1f}"
