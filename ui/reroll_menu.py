import pygame

from meta.equipment import ARMOR_MATERIALS
from meta.items import item_display_name, sorted_affixes
from settings import (
    AFFIX_STAT_NAMES,
    ITEM_RARITIES,
    LEGENDARY_POWERS,
    REROLL_COST,
    SCREEN_WIDTH,
)
from ui.button_menu import ButtonMenu


# Ряды предметов пула: та же сетка, что в меню разбора
ROW_WIDTH = 260
FIRST_Y = 120
ROW_HEIGHT = 62
ROW_STEP = 66
BACK_Y = 506
MAX_ROWS = 5

# Ряд выбранного предмета: строка имени + кнопка реролла на каждый аффикс
AFFIX_FIRST_Y = 140
NAME_HEIGHT = 18
AFFIX_HEIGHT = 40
AFFIX_STEP = 44

# Процентные статы аффиксов; откат оружия снижается - с минусом
PERCENT_STATS = {"crit_chance", "crit_damage", "attack_size", "cooldown", "exp_gain", "coin_luck"}

RARITY_BY_ID = {rarity.id: rarity for rarity in ITEM_RARITIES}


class RerollMenu(ButtonMenu):
    """Реролл аффиксов предметов пула за тряпки, как в Diablo III.

    Шаг 1 - выбор предмета из пула. Шаг 2 - выбор аффикса: первый
    реролл зачаровывает выбранный стат, прочие аффиксы запираются
    навсегда (показываются серыми с «запечатан»), зачарованный можно
    крутить дальше по цене редкости. Надетые предметы не рероллятся:
    сначала снимите их в инвентаре.
    """

    def __init__(self, meta_save):
        super().__init__("РЕРОЛЛ АФФИКСОВ")
        self.meta_save = meta_save
        self.tiny_font = pygame.font.Font(None, 14)
        self.selected_uid: int | None = None
        self._item_names: list[tuple[object, int]] = []
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []
        self._item_names = []

        if self.selected_uid is None:
            self._build_pool()
        else:
            self._build_affixes()

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                BACK_Y,
                ROW_WIDTH,
                36,
                "Назад" if self.selected_uid is None else "К предметам",
                self.go_back if self.selected_uid is None else self._back_to_pool,
            )
        )

    def _build_pool(self):
        """Шаг 1: ряды предметов, клик выбирает предмет для реролла"""
        y = FIRST_Y
        for item in self.meta_save.inventory[:MAX_ROWS]:
            if y + ROW_HEIGHT > BACK_Y:
                break
            self._item_names.append((item, y))
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                    y,
                    ROW_WIDTH,
                    ROW_HEIGHT - 4,
                    "",
                    lambda picked=item.uid: self._select_item(picked),
                    hint="выбрать аффикс",
                )
            )
            y += ROW_STEP

    def _build_affixes(self):
        """Шаг 2: кнопки аффиксов выбранного предмета"""
        item = self._selected_item()
        if item is None:
            self.selected_uid = None
            self._build_pool()
            return
        self._item_names.append((item, AFFIX_FIRST_Y))
        material_id, count = REROLL_COST[item.rarity]
        material = ARMOR_MATERIALS[material_id]
        affixes = sorted_affixes(item)
        for index, affix in enumerate(affixes):
            locked = item.enchanted is not None and affix.stat_id != item.enchanted
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                    AFFIX_FIRST_Y + NAME_HEIGHT + index * AFFIX_STEP,
                    ROW_WIDTH,
                    AFFIX_HEIGHT,
                    self._affix_line(affix),
                    lambda picked=(item.uid, affix.stat_id): (
                        self._click_reroll(*picked)
                    ),
                    hint=(
                        "запечатан навсегда" if locked
                        else f"реролл -{count} {material.short_name}"
                    ),
                    disabled=locked,
                )
            )
        # Легендарное свойство рероллом не меняется - показываем запертым
        if item.legendary_power:
            power = LEGENDARY_POWERS[item.legendary_power]
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - ROW_WIDTH // 2,
                    AFFIX_FIRST_Y + NAME_HEIGHT + len(affixes) * AFFIX_STEP,
                    ROW_WIDTH,
                    AFFIX_HEIGHT,
                    f"★ {power.name}",
                    lambda: None,
                    hint="легендарное свойство - запечатано навсегда",
                    disabled=True,
                )
            )

    def _selected_item(self):
        return next(
            (
                item
                for item in self.meta_save.inventory
                if item.uid == self.selected_uid
            ),
            None,
        )

    def _select_item(self, uid: int):
        """Шаг 2: аффиксы выбранного предмета"""
        self.selected_uid = uid
        self._build_buttons()

    def _back_to_pool(self):
        """Вернуться к выбору предмета"""
        self.selected_uid = None
        self._build_buttons()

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
            screen.blit(
                surface,
                (SCREEN_WIDTH // 2 - surface.get_width() // 2, y + 4),
            )
            if item.legendary_power:
                power = LEGENDARY_POWERS[item.legendary_power]
                line = self.tiny_font.render(
                    f"★ {power.name}", True, rarity.color
                )
                screen.blit(
                    line,
                    (SCREEN_WIDTH // 2 - line.get_width() // 2, y + 18),
                )

    def draw(self, screen):
        self._draw_background(screen)
        for button in self.buttons:
            button.draw(screen, self.font, self.small_font)
        self._draw_pool(screen)
