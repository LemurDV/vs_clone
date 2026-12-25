from assets.cache import get_image
from meta.characters import CHARACTERS
from meta.weapons import DEFAULT_WEAPON_ID, STARTER_WEAPONS
from settings import ITEM_RARITIES, SCREEN_WIDTH
from ui.button_menu import ButtonMenu
from ui.inventory_menu import InventoryMenu
from ui.weapon_menu import WeaponMenu


# Варианты сложности: стартовый тир врагов в забеге
DIFFICULTY_OPTIONS = [
    ("Лёгкая", 1),
    ("Средняя", 2),
    ("Сложная", 3),
    ("Кошмар", 4),
]

# Сетка меню: компактные ячейки с воздухом между рядами
CELL_WIDTH = 176
CELL_HEIGHT = 42
CELL_GAP = 12

# Ряд героев: 4 кнопки в одну строку по центру
CHARACTER_WIDTH = 180
CHARACTERS_X = SCREEN_WIDTH // 2 - (
    len(CHARACTERS) * CHARACTER_WIDTH + (len(CHARACTERS) - 1) * CELL_GAP
) // 2
CHARACTER_GRID_Y = 150

WEAPON_CELL_WIDTH = 96
WEAPON_CELL_GAP = 6
WEAPONS_X = SCREEN_WIDTH // 2 - (
    len(STARTER_WEAPONS) * WEAPON_CELL_WIDTH
    + (len(STARTER_WEAPONS) - 1) * WEAPON_CELL_GAP
) // 2
WEAPONS_Y = 232

# Карусель сложности: [<] название [>]
DIFFICULTY_Y = 314
ARROW_WIDTH = 44
DIFFICULTY_LABEL_WIDTH = 220
DIFFICULTY_GAP = 10
DIFFICULTY_X = SCREEN_WIDTH // 2 - (
    2 * ARROW_WIDTH + DIFFICULTY_LABEL_WIDTH + 2 * DIFFICULTY_GAP
) // 2

# Большая кнопка старта забега
START_Y = 388
START_WIDTH = 260
START_HEIGHT = 52

# Нижний ряд мелких действий: инвентарь, магазин, настройка разбора
SMALL_Y = 468
SMALL_WIDTH = 170
SMALL_HEIGHT = 30
SMALL_GAP = 14
SMALL_X = SCREEN_WIDTH // 2 - (
    3 * SMALL_WIDTH + 2 * SMALL_GAP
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
        for index, rarity in enumerate(ITEM_RARITIES):
            self.buttons.append(
                self.make_button(
                    SMALL_X + index * (SMALL_WIDTH + SMALL_GAP),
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
    """Начало игры: персонаж, стартовое оружие, сложность - и в бой"""

    def __init__(self, meta_save):
        super().__init__("VAMPIRE SURVIVORS CLONE")
        self.meta_save = meta_save
        # Результат: (Character, weapon_class, difficulty_tier) или None
        self.result = None
        self.app_running = True
        self.gold_label = f"Золото: {meta_save.gold}"
        self.selected_character = CHARACTERS[0]
        self.selected_weapon = self._find_owned_weapon(DEFAULT_WEAPON_ID)
        self.selected_difficulty = 1
        self._build_buttons()

    def _find_owned_weapon(self, weapon_id):
        for weapon in STARTER_WEAPONS:
            if weapon.id == weapon_id and self.meta_save.is_weapon_owned(
                weapon.id
            ):
                return weapon
        return STARTER_WEAPONS[0]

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
                    icon=get_image(character.sprite_path, (30, 38)),
                )
            )

        # Оружия пула; некупленные серые и заблокированы
        for index, weapon in enumerate(STARTER_WEAPONS):
            owned = self.meta_save.is_weapon_owned(weapon.id)
            self.buttons.append(
                self.make_button(
                    WEAPONS_X + index * (WEAPON_CELL_WIDTH + WEAPON_CELL_GAP),
                    WEAPONS_Y,
                    WEAPON_CELL_WIDTH,
                    CELL_HEIGHT,
                    weapon.short_name,
                    lambda selected=weapon: self._select_weapon(selected),
                    disabled=not owned,
                    selected=self.selected_weapon is weapon,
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
            ("Магазин оружий", self._open_weapon_shop),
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
        for name, tier in DIFFICULTY_OPTIONS:
            if tier == self.selected_difficulty:
                return name
        return DIFFICULTY_OPTIONS[0][0]

    def _step_difficulty(self, step):
        tiers = [tier for _, tier in DIFFICULTY_OPTIONS]
        index = tiers.index(self.selected_difficulty)
        self.selected_difficulty = tiers[(index + step) % len(tiers)]
        self._build_buttons()

    def _select_character(self, character):
        self.selected_character = character
        self._build_buttons()

    def _select_weapon(self, weapon):
        self.selected_weapon = weapon
        self._build_buttons()

    def _start_run(self):
        self.result = (
            self.selected_character,
            self.selected_weapon.weapon_class,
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

    def _open_weapon_shop(self):
        if not WeaponMenu(self.meta_save).run():
            self.app_running = False
            self.active = False
            return
        self.selected_weapon = self._find_owned_weapon(
            self.selected_weapon.id
        )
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

    def go_back(self):
        """ESC в стартовом меню - выход из приложения"""
        self.active = False
        self.app_running = False
