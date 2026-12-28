import pygame

from entities.loot.loot_item import LootItem
from settings import POWER_ORB_TYPES, WHITE


class PowerOrb(LootItem):
    """Сфера силы: подбираемый бонус, падающий с врагов.

    Мгновенные сферы (магнетизм, бомба) применяются сразу при подборе,
    временные активируют бафф через BuffManager игрока. Спрайт -
    плейсхолдер: цветной круг цвета сферы.
    """

    SIZE = 22

    def __init__(self, x, y, orb_id):
        super().__init__(x=x, y=y, width=self.SIZE, height=self.SIZE)
        self.orb_id = orb_id
        self.orb_type = POWER_ORB_TYPES[orb_id]
        self.sprite = self.make_placeholder_sprite()

    def make_placeholder_sprite(self):
        """Плейсхолдер: цветной круг с белой окантовкой"""
        sprite = pygame.Surface((self.SIZE, self.SIZE), pygame.SRCALPHA)
        center = self.SIZE // 2
        pygame.draw.circle(sprite, self.orb_type.color, (center, center), 10)
        pygame.draw.circle(sprite, WHITE, (center, center), 10, 1)
        return sprite

    def apply(self, player, game):
        if self.orb_id == "magnetism":
            player.magnetize_all_loot(game)
        elif self.orb_id == "bomb":
            player.explode_bomb(game, self.rect.centerx, self.rect.centery)
        else:
            # Временные баффы: не стакаются, повторный подбор обновляет таймер
            player.buffs.activate(self.orb_type, game.game_time)

    def draw(self, screen, camera):
        screen.blit(self.sprite, camera.apply(self.rect))
