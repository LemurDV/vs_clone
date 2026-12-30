from assets.cache import get_image
from meta.characters import CHARACTERS
from meta.weapons import get_starter_weapon
from settings import (
    ITEM_RARITIES,
    MAX_TIER,
    SCREEN_WIDTH,
    difficulty_tier_data,
)
from ui.button_menu import ButtonMenu
from ui.inventory_menu import InventoryMenu


# Диапазон сложностей: тиры 1..MAX_TIER; 5+ - уровни Кошмара
# («Кошмар N» = тир 4 + N, план 2026-12-28-nightmare-levels)

# Сетка меню: компактные ячейки с воздухом между рядами
CELL_WIDTH = 176
CELL_HEIGHT = 42
CELL_GAP = 8

# Ряд героев: 6 кнопок в одну строку по центру
CHARACTER_WIDTH = 118
CHARACTERS_X = SCREEN_WIDTH // 2 - (
    len(CHARACTERS) * CHARACTER_WIDTH + (len(CHARACTERS) - 1) * CELL_GAP
) // 2
CHARACTER_GRID_Y = 150

# Карусель сложности: [<] название [>]
DIFFICULTY_Y = 236
ARROW_WIDTH = 44
DIFFICULTY_LABEL_WIDTH = 220
DIFFICULTY_GAP = 10
DIFFICULTY_X = SCREEN_WIDTH // 2 - (
    2 * ARROW_WIDTH + DIFFICULTY_LABEL_WIDTH + 2 * DIFFICULTY_GAP
) // 2

# Большая кнопка старта забега
START_Y = 310
START_WIDTH = 260
START_HEIGHT = 52

# Нижний ряд мелких действий: инвентарь, настройка разбора
SMALL_Y = 392
SMALL_WIDTH = 170
SMALL_HEIGHT = 30
SMALL_GAP = 14
SMALL_X = SCREEN_WIDTH // 2 - (
    2 * SMALL_WIDTH + SMALL_GAP
) // 2

AUTO_SALVAGE_LABELS = {
    "white": "Белое",
    "blue": "Синее",
    "purple": "Фиолетовое",
    "orange": "Оранжевое",
}


class AutoSalvageMenu(ButtonMenu):
    """Настройка авторазбора: какие редкости сразу разбирать на тряпки"""

    def __init__(self, meta_save):
        super().__init__("АВТОРАЗБОР")
        self.meta_save = meta_save
        self._build_buttons()

    def _build_buttons(self):
        self.buttons = []
        # Сетка под фактическое число редкостей: SMALL_X рассчитан
        # на два нижних действия стартового меню, при 4 кнопках
        # последние уезжали за правый край экрана
        count = len(ITEM_RARITIES)
        row_width = count * SMALL_WIDTH + (count - 1) * SMALL_GAP
        row_x = SCREEN_WIDTH // 2 - row_width // 2
        for index, rarity in enumerate(ITEM_RARITIES):
            self.buttons.append(
                self.make_button(
                    row_x + index * (SMALL_WIDTH + SMALL_GAP),
                    200,
                    SMALL_WIDTH,
                    36,
                    AUTO_SALVAGE_LABELS[rarity.id],
                    lambda rarity_id=rarity.id: self._toggle(rarity_id),
                    selected=rarity.id in self.meta_save.auto_salvage,
                )
            )
        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 80,
                300,
                160,
                40,
                "Готово",
                self.go_back,
            )
        )

    def _toggle(self, rarity_id):
        self.meta_save.toggle_auto_salvage(rarity_id)
        self.meta_save.save()
        self._build_buttons()


class StartMenu(ButtonMenu):
    """Начало игры: персонаж (со своим стартовым оружием), сложность - и в бой"""

    def __init__(self, meta_save):
        super().__init__("VAMPIRE SURVIVORS CLONE")
        self.meta_save = meta_save
        # Результат: (Character, weapon_class, difficulty_tier) или None
        self.result = None
        self.app_running = True
        self.gold_label = f"Золото: {meta_save.gold}"
        self.selected_character = CHARACTERS[0]
        self.selected_difficulty = 1
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = f"Золото: {self.meta_save.gold}"
        self.buttons = []

        # Ряд героев в одну строку (особенности - строкой под рядом)
        for index, character in enumerate(CHARACTERS):
            self.buttons.append(
                self.make_button(
                    CHARACTERS_X + index * (CHARACTER_WIDTH + CELL_GAP),
                    CHARACTER_GRID_Y,
                    CHARACTER_WIDTH,
                    CELL_HEIGHT,
                    character.name,
                    lambda selected=character: self._select_character(selected),
                    selected=self.selected_character is character,
                    icon=get_image(character.sprite_path, (24, 30)),
                )
            )

        # Карусель сложности: [<] название [>]
        self.buttons.append(
            self.make_button(
                DIFFICULTY_X,
                DIFFICULTY_Y,
                ARROW_WIDTH,
                40,
                "<",
                lambda: self._step_difficulty(-1),
            )
        )
        self.buttons.append(
            self.make_button(
                DIFFICULTY_X + ARROW_WIDTH + DIFFICULTY_GAP,
                DIFFICULTY_Y,
                DIFFICULTY_LABEL_WIDTH,
                40,
                self._difficulty_name(),
                lambda: None,
                disabled=True,
            )
        )
        self.buttons.append(
            self.make_button(
                DIFFICULTY_X + ARROW_WIDTH + DIFFICULTY_GAP + DIFFICULTY_LABEL_WIDTH + DIFFICULTY_GAP,
                DIFFICULTY_Y,
                ARROW_WIDTH,
                40,
                ">",
                lambda: self._step_difficulty(1),
            )
        )

        # Единственная большая кнопка - старт забега
        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - START_WIDTH // 2,
                START_Y,
                START_WIDTH,
                START_HEIGHT,
                "В БОЙ",
                self._start_run,
            )
        )

        # Нижний ряд мелких действий
        actions = [
            ("Инвентарь", self._open_inventory),
            ("Разбор", self._open_auto_salvage),
        ]
        for index, (label, on_click) in enumerate(actions):
            self.buttons.append(
                self.make_button(
                    SMALL_X + index * (SMALL_WIDTH + SMALL_GAP),
                    SMALL_Y,
                    SMALL_WIDTH,
                    SMALL_HEIGHT,
                    label,
                    on_click,
                    small=True,
                )
            )

    def _difficulty_name(self):
        return difficulty_tier_data(self.selected_difficulty).name

    def _step_difficulty(self, step):
        index = self.selected_difficulty - 1
        self.selected_difficulty = (index + step) % MAX_TIER + 1
        self._build_buttons()

    def _select_character(self, character):
        self.selected_character = character
        self._build_buttons()

    def _start_run(self):
        self.result = (
            self.selected_character,
            get_starter_weapon(
                self.selected_character.starter_weapon_id
            ).weapon_class,
            self.selected_difficulty,
        )
        self.active = False

    def _open_inventory(self):
        if not InventoryMenu(self.meta_save).run():
            # Крест окна в подменю - закрываем приложение
            self.app_running = False
            self.active = False
            return
        self._build_buttons()

    def _open_auto_salvage(self):
        if not AutoSalvageMenu(self.meta_save).run():
            self.app_running = False
            self.active = False
            return
        self._build_buttons()

    def run(self):
        """Вернуть (персонаж, класс оружия, тир сложности) или None (выход)"""
        super().run()
        return self.result

    def draw(self, screen):
        super().draw(screen)
        # Особенности выбранного героя под рядом портретов
        description = self.small_font.render(
            self.selected_character.description, True, (200, 200, 200)
        )
        screen.blit(
            description,
            (
                SCREEN_WIDTH // 2 - description.get_width() // 2,
                CHARACTER_GRID_Y + CELL_HEIGHT + 8,
            ),
        )
        # Ручки выбранной сложности под каруселью: что значит «Кошмар N»
        tier_data = difficulty_tier_data(self.selected_difficulty)
        hint = self.small_font.render(
            f"Враги: HP x{tier_data.health_start:g}, "
            f"урон x{tier_data.damage_start:g}",
            True,
            (200, 200, 200),
        )
        screen.blit(
            hint,
            (
                SCREEN_WIDTH // 2 - hint.get_width() // 2,
                DIFFICULTY_Y + 46,
            ),
        )

    def go_back(self):
        """ESC в стартовом меню - выход из приложения"""
        self.active = False
        self.app_running = False
