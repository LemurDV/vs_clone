from assets.cache import get_image
from entities.loot.loot_item import LootItem


class ExperienceOrb(LootItem):
    """Сфера опыта"""

    def __init__(self, x, y, value):
        super().__init__(
            x=x,
            y=y,
            width=20,
            height=20,
        )
        self.value = value
        self.sprite = get_image("assets/items/exp_orb.jpg", (20, 20))

    def apply(self, player, game):
        player.add_experience(self.value)

    def draw(self, screen, camera):
        screen.blit(self.sprite, camera.apply(self.rect))
