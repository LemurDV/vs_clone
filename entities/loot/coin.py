from assets.cache import get_image
from entities.loot.loot_item import LootItem
from settings import YELLOW


class Coin(LootItem):
    def __init__(self, x, y, value=1):
        super().__init__(x, y, width=10, height=10)
        self.value = value
        self.color = YELLOW
        self.sprite = get_image("assets/items/gold_coin.jpg", (25, 25))

    def apply(self, player, game):
        player.add_coin(self.value)
        # Событие подбора монеты для легендарных свойств (Золотое здоровье)
        player.on_coin_picked(self.value)
        game.particle_system.add_gold_text(
            x=player.x,
            y=player.y - 40,
            value=self.value,
        )

    def draw(self, screen, camera):
        screen.blit(self.sprite, camera.apply(self.rect))
