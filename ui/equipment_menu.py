import pygame

from entities.equipment_art import get_equipment_icon
from meta.characters import CHARACTERS
from meta.equipment import (
    ARMOR_MATERIALS,
    EQUIPMENT_SLOTS,
    EQUIPMENT_STATS,
    MAX_EQUIPMENT_LEVEL,
    tier_for_level,
    upgrade_cost,
)
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu


CARD_WIDTH = 560
CARD_HEIGHT = 76
CARD_GAP = 14
CARDS_Y = 200


class EquipmentMenu(ButtonMenu):
    """Экипировка героя: проточка слотов кусками с элиток и золотом"""

    def __init__(self, meta_save):
        super().__init__("ЭКИПИРОВКА")
        self.meta_save = meta_save
        self.selected_character = CHARACTERS[0]
        self.card_rects: list[pygame.Rect] = []
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []

        # Ряд выбора героя
        cell_width, cell_gap = 200, 40
        grid_x = SCREEN_WIDTH // 2 - (3 * cell_width + 2 * cell_gap) // 2
        for index, character in enumerate(CHARACTERS):
            self.buttons.append(
                self.make_button(
                    grid_x + index * (cell_width + cell_gap),
                    140,
                    cell_width,
                    40,
                    character.name,
                    lambda selected=character: self._select_character(selected),
                    selected=self.selected_character is character,
                )
            )

        # Карточки слотов с кнопкой "Улучшить"
        self.card_rects = []
        y = CARDS_Y
        for slot in EQUIPMENT_SLOTS:
            card = pygame.Rect(
                SCREEN_WIDTH // 2 - CARD_WIDTH // 2, y, CARD_WIDTH, CARD_HEIGHT
            )
            self.card_rects.append(card)
            self.buttons.append(self._make_upgrade_button(slot, card))
            y += CARD_HEIGHT + CARD_GAP

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 70, y + 10, 140, 36, "Назад", self.go_back
            )
        )

    def _materials_label(self) -> str:
        counts = [
            self.meta_save.materials.get(material.id, 0)
            for material in ARMOR_MATERIALS.values()
        ]
        return (
            f"Золото: {self.meta_save.gold} | Синие: {counts[0]} | "
            f"Фиолетовые: {counts[1]} | Оранжевые: {counts[2]}"
        )

    def _make_upgrade_button(self, slot, card: pygame.Rect):
        character_id = self.selected_character.id
        level = self.meta_save.equipment_level(character_id, slot.id)
        affordable = self.meta_save.can_upgrade_equipment(character_id, slot.id)
        return self.make_button(
            card.right - 128,
            card.centery - 18,
            116,
            36,
            "Улучшить",
            lambda slot_id=slot.id: self._upgrade(slot_id),
            disabled=not affordable,
        )

    def _select_character(self, character):
        self.selected_character = character
        self._build_buttons()

    def _upgrade(self, slot_id: str):
        if self.meta_save.upgrade_equipment(self.selected_character.id, slot_id):
            self.meta_save.save()
            self._build_buttons()

    def _format_bonus(self, slot_id: str, level: int) -> str:
        per_level = EQUIPMENT_STATS[slot_id]["per_level"]
        total = per_level * level
        if per_level < 1:
            return f"+{total * 100:.0f}%"
        return f"+{total:g}"

    def _cost_text(self, slot_id: str, level: int) -> str:
        material_id, count, gold = upgrade_cost(level)
        material = ARMOR_MATERIALS[material_id]
        return (
            f"Цена: {count} {material.short_name} + {gold} золота"
        )

    def draw(self, screen):
        self._draw_background(screen)
        self._draw_cards(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)

    def _draw_cards(self, screen):
        character_id = self.selected_character.id
        for slot, card in zip(EQUIPMENT_SLOTS, self.card_rects):
            level = self.meta_save.equipment_level(character_id, slot.id)
            tier = tier_for_level(level)

            pygame.draw.rect(screen, (25, 25, 25), card)
            pygame.draw.rect(screen, tier.color, card, 2)

            icon = get_equipment_icon(slot.id, tier.color)
            screen.blit(icon, (card.x + 14, card.centery - 20))

            title = self.font.render(
                f"{slot.name} - {tier.name.lower()}, ур. {level}/{MAX_EQUIPMENT_LEVEL}",
                True,
                (255, 255, 255),
            )
            screen.blit(title, (card.x + 66, card.y + 12))

            stat = EQUIPMENT_STATS[slot.id]
            if level >= MAX_EQUIPMENT_LEVEL:
                detail = (
                    f"{stat['name']} {self._format_bonus(slot.id, level)} - МАКС"
                )
            else:
                detail = (
                    f"{stat['name']} {self._format_bonus(slot.id, level)}"
                    f" | {self._cost_text(slot.id, level)}"
                )
            hint = self.small_font.render(detail, True, (150, 150, 150))
            screen.blit(hint, (card.x + 66, card.y + 42))
