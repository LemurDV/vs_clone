import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import item_display_name, sorted_affixes
from settings import (
    AFFIX_STAT_NAMES,
    ITEM_RARITIES,
    REROLL_COST,
    SCREEN_WIDTH,
)
from ui.button_menu import ButtonMenu


# Ряды предметов пула: та же сетка, что в меню разбора
ROW_WIDTH = 260
FIRST_Y = 120
# Ряд предмета: строка имени + кнопка реролла на каждый аффикс
NAME_HEIGHT = 18
AFFIX_HEIGHT = 40
AFFIX_STEP = 44
BACK_Y = 506
MAX_ROWS = 5

# Процентные статы аффиксов; откат оружия снижается - с минусом
PERCENT_STATS = {"crit_chance", "crit_damage", "attack_size", "cooldown"}

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}


class RerollMenu(ButtonMenu):
    """Реролл аффиксов предметов пула за тряпки.

    Каждый аффикс предмета - отдельная кнопка: клик перероллит только
    его (стат выпадает заново, не совпадая с прочими аффиксами
    предмета), остальные аффиксы не трогаются. Слот, редкость и uid
    те же, цена - в подписи кнопки. Надетые предметы не рероллятся:
    сначала снимите их в инвентаре.
    """

    def __init__(self, meta_save):
        super().__init__("РЕРОЛЛ АФФИКСОВ")
        self.meta_save = meta_save
        self.tiny_font = pygame.font.Font(None, 14)
        self._item_names: list[tuple[object, int]] = []
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._item_names = []

        y = FIRST_Y
        for item in self.meta_save.inventory[:MAX_ROWS]:
            name_height = NAME_HEIGHT + len(item.affixes) * AFFIX_STEP
            if y + name_height > BACK_Y:
                break
            self._item_names.append((item, y))
            material_id, count = REROLL_COST[item.rarity]
            material = ARMOR_MATERIALS[material_id]
            for affix in sorted_affixes(item):
                self.buttons.append(
                    self.make_button(
                        SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                        y + NAME_HEIGHT,
                        ROW_WIDTH,
                        AFFIX_HEIGHT,
                        self._affix_line(affix),
                        lambda picked=(item.uid, affix.stat_id): (
                            self._click_reroll(*picked)
                        ),
                        hint=f"реролл -{count} {material.short_name}",
                    )
                )
            y += name_height

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                BACK_Y,
                ROW_WIDTH,
                36,
                "Назад",
                self.go_back,
            )
        )

    def _materials_label(self) -> str:
        parts = [
            f"{material.name}: {self.meta_save.materials.get(material.id, 0)}"
            for material in ARMOR_MATERIALS.values()
        ]
        return " | ".join(parts)

    def _click_reroll(self, uid: int, stat_id: str):
        """Перероллить аффикс: тряпки списываются, стат выпадает заново"""
        if self.meta_save.reroll_affix(uid, stat_id):
            self.meta_save.save()
        self._build_buttons()

    def _affix_line(self, affix) -> str:
        """Строка аффикса: короткое имя стата, затем значение"""
        short = AFFIX_STAT_NAMES[affix.stat_id][1]
        if affix.stat_id not in PERCENT_STATS:
            return f"{short} +{affix.value:g}"
        if affix.stat_id == "cooldown":
            # Откат применяется отрицательно - показываем снижение
            return f"{short} -{affix.value * 100:g}%"
        return f"{short} +{affix.value * 100:g}%"

    def _draw_pool(self, screen):
        for item, y in self._item_names:
            rarity = RARITY_BY_ID[item.rarity]
            name = f"{item_display_name(item)} [{rarity.name}]"
            surface = self.tiny_font.render(name, True, rarity.color)
            screen.blit(surface, (SCREEN_WIDTH // 2 - ROW_WIDTH // 2 + 6, y))

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_pool(screen)
