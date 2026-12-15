from assets.cache import get_image
from entities.loot.loot_item import LootItem
from settings import GREEN


class HealthPotion(LootItem):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.heal_amount = 10
        self.color = GREEN
        self.sprite = get_image("assets/items/heal_potion.jpg", (15, 15))

    def apply(self, player, game):
        player.heal(self.heal_amount)
        game.particle_system.add_heal_text(
            x=player.x,
            y=player.y,
            heal=self.heal_amount,
        )

    def draw(self, screen, camera):
        screen.blit(self.sprite, camera.apply(self.rect))
