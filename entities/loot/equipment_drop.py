import pygame

from entities.loot.loot_item import LootItem
from meta.equipment import ARMOR_MATERIALS
from meta.items import item_display_name
from settings.items import ITEM_RARITIES, SALVAGE_REWARDS
from settings.legendary_powers import LEGENDARY_POWERS


# Нейтральный цвет основы: спрайтов брони пока нет
_BASE_COLOR = (150, 150, 150)

_RARITIES = {rarity.id: rarity for rarity in ITEM_RARITIES}


def _lighten(color, factor: float) -> tuple:
    return tuple(min(255, int(c + (255 - c) * factor)) for c in color)


def _item_icon(rarity_color) -> pygame.Surface:
    """Иконка предмета для лут-фида: ромб с рамкой цвета редкости"""
    icon = pygame.Surface((20, 20), pygame.SRCALPHA)
    body = [(10, 2), (18, 10), (10, 18), (2, 10)]
    pygame.draw.polygon(icon, _BASE_COLOR, body)
    pygame.draw.polygon(icon, rarity_color, body, 2)
    return icon


class EquipmentDrop(LootItem):
    """Подобранный предмет экипировки, падает с врагов"""

    def __init__(self, x, y, item):
        super().__init__(x, y, width=20, height=20)
        self.item = item

    def apply(self, player, game):
        rarity = _RARITIES[self.item.rarity]
        # Авторазбор: редкости из настроек сразу уходят в тряпки мета-банка
        # (без множителя сложности - как обычный разбор в меню)
        meta_save = getattr(game, "meta_save", None)
        if meta_save is not None and self.item.rarity in meta_save.auto_salvage:
            material_id, count = SALVAGE_REWARDS[self.item.rarity]
            material = ARMOR_MATERIALS[material_id]
            meta_save.materials[material_id] = (
                meta_save.materials.get(material_id, 0) + count
            )
            game.add_loot_notification(
                icon=_item_icon(rarity.color),
                text=f"Разобрано: {material.name} +{count}",
                color=rarity.color,
            )
            return
        player.run_inventory.append(self.item)
        name = f"{item_display_name(self.item)} [{rarity.name}]"
        if self.item.legendary_power:
            power = LEGENDARY_POWERS[self.item.legendary_power]
            # Имя эффекта уже в названии предмета [Двойной тик] -
            # добавляем микро-описание
            name += f" — {power.short}"
        game.add_loot_notification(
            icon=_item_icon(rarity.color),
            text=name,
            color=rarity.color,
        )

    def draw(self, screen, camera):
        # Плейсхолдер: спрайтов брони нет - ромб нейтрального цвета
        # с рамкой цвета редкости, пока не появится арт
        rarity = _RARITIES[self.item.rarity]
        center = camera.apply(self.rect).center
        body = [
            (center[0], center[1] - 10),
            (center[0] + 10, center[1]),
            (center[0], center[1] + 10),
            (center[0] - 10, center[1]),
        ]
        pygame.draw.polygon(screen, _lighten(_BASE_COLOR, 0.3), body)
        pygame.draw.polygon(screen, rarity.color, body, 2)
