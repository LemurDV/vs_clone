from assets.cache import get_image
from entities.loot.loot_item import LootItem
from settings import GEM_FIRE, GEM_SPRITES, GREEN


GEM_NAMES = {GEM_FIRE: "Огненный самоцвет"}


class GemDrop(LootItem):
    """Самоцвет-элемент, падающий с эпических и легендарных элиток."""

    def __init__(self, x, y, gem_id: str):
        super().__init__(x, y, width=20, height=20)
        self.gem_id = gem_id
        self.image = get_image(GEM_SPRITES[gem_id], (20, 20))

    def apply(self, player, game):
        player.add_gem(self.gem_id)
        game.add_loot_notification(
            icon=self.image,
            text=GEM_NAMES.get(self.gem_id, "Самоцвет"),
            color=GREEN,
        )

    def draw(self, screen, camera):
        if self.active:
            screen.blit(self.image, camera.apply(self.rect).topleft)
