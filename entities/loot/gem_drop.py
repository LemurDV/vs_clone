from assets.cache import get_image
from entities.loot.loot_item import LootItem
from settings import (
    BLEED,
    BURN,
    GEM_BLOOD,
    GEM_FIRE,
    GEM_SPRITES,
    GEM_TOXIC,
    GEM_WATER,
    GEM_WIND,
    GREEN,
    LIGHT_BLUE,
    POISON,
    WHITE,
)


# Имена для лут-фида и цвета по элементу камня
GEM_NAMES = {
    GEM_FIRE: "Огненный самоцвет",
    GEM_TOXIC: "Ядовитый самоцвет",
    GEM_BLOOD: "Кровавый самоцвет",
    GEM_WATER: "Водяной самоцвет",
    GEM_WIND: "Ветряной самоцвет",
}

GEM_COLORS = {
    GEM_FIRE: BURN,
    GEM_TOXIC: POISON,
    GEM_BLOOD: BLEED,
    GEM_WATER: LIGHT_BLUE,
    GEM_WIND: WHITE,
}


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
            color=GEM_COLORS.get(self.gem_id, GREEN),
        )

    def draw(self, screen, camera):
        if self.active:
            screen.blit(self.image, camera.apply(self.rect).topleft)
