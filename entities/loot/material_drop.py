import pygame

from entities.loot.loot_item import LootItem
from meta.equipment import ARMOR_MATERIALS


def _lighten(color, factor: float) -> tuple:
    return tuple(min(255, int(channel + (255 - channel) * factor)) for channel in color)


class MaterialDrop(LootItem):
    """Тряпки для прокачки брони, падают с элиток по их редкости"""

    def __init__(self, x, y, material_id: str):
        super().__init__(x, y, width=12, height=12)
        self.material = ARMOR_MATERIALS[material_id]

    def apply(self, player, game):
        player.add_material(self.material.id)
        game.particle_system.add_material_text(
            x=player.x,
            y=player.y - 40,
            text=self.material.name,
            color=_lighten(self.material.color, 0.35),
        )

    def draw(self, screen, camera):
        # Спрайтов для материалов нет: крупный яркий ромб с свечением,
        # рисуем больше хитбокса, чтобы дроп был заметен
        center = camera.apply(self.rect).center

        glow = [(center[0], center[1] - 14), (center[0] + 14, center[1]),
                (center[0], center[1] + 14), (center[0] - 14, center[1])]
        pygame.draw.polygon(
            screen, _lighten(self.material.color, 0.6), glow
        )

        body = [(center[0], center[1] - 9), (center[0] + 9, center[1]),
                (center[0], center[1] + 9), (center[0] - 9, center[1])]
        pygame.draw.polygon(screen, self.material.color, body)
        pygame.draw.polygon(
            screen, _lighten(self.material.color, 0.8), body, 2
        )
