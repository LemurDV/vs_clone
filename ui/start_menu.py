from meta.characters import CHARACTERS
from meta.weapons import DEFAULT_WEAPON_ID, STARTER_WEAPONS
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu
from ui.improvements_menu import ImprovementsMenu
from ui.weapon_menu import WeaponMenu


# Варианты сложности: стартовый тир врагов в забеге
DIFFICULTY_OPTIONS = [
    ("Лёгкая", 1),
    ("Обычная", 2),
    ("Сложная", 3),
]

# Сетка меню: компактные ячейки с воздухом между рядами
CELL_WIDTH = 200
CELL_HEIGHT = 42
CELL_GAP = 40
GRID_X = SCREEN_WIDTH // 2 - (3 * CELL_WIDTH + 2 * CELL_GAP) // 2

WEAPON_CELL_WIDTH = 112
WEAPON_CELL_GAP = 12
WEAPONS_X = SCREEN_WIDTH // 2 - (
    len(STARTER_WEAPONS) * WEAPON_CELL_WIDTH
    + (len(STARTER_WEAPONS) - 1) * WEAPON_CELL_GAP
) // 2


class StartMenu(ButtonMenu):
    """Начало игры: персонаж, стартовое оружие и сложность в одной сетке"""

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

        # Ряд 1: персонажи
        for index, character in enumerate(CHARACTERS):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index),
                    150,
                    CELL_WIDTH,
                    CELL_HEIGHT,
                    character.name,
                    lambda selected=character: self._select_character(selected),
                    selected=self.selected_character is character,
                )
            )

        # Ряд 2: все оружия пула; некупленные серые и заблокированы
        for index, weapon in enumerate(STARTER_WEAPONS):
            owned = self.meta_save.is_weapon_owned(weapon.id)
            self.buttons.append(
                self.make_button(
                    WEAPONS_X + index * (WEAPON_CELL_WIDTH + WEAPON_CELL_GAP),
                    222,
                    WEAPON_CELL_WIDTH,
                    CELL_HEIGHT,
                    weapon.short_name,
                    lambda selected=weapon: self._select_weapon(selected),
                    disabled=not owned,
                    selected=self.selected_weapon is weapon,
                )
            )

        # Подпись сложности (неактивная кнопка вместо текстового лейбла)
        self.buttons.append(
            self.make_button(
                GRID_X,
                296,
                3 * CELL_WIDTH + 2 * CELL_GAP,
                26,
                "СЛОЖНОСТЬ",
                lambda: None,
                disabled=True,
            )
        )

        # Ряд 3: сложность
        for index, (name, tier) in enumerate(DIFFICULTY_OPTIONS):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index),
                    334,
                    CELL_WIDTH,
                    40,
                    name,
                    lambda tier=tier: self._select_difficulty(tier),
                    selected=self.selected_difficulty == tier,
                )
            )

        # Ряд 4: действия
        actions = [
            ("В БОЙ", self._start_run),
            ("Улучшения", self._open_improvements),
            ("Магазин оружий", self._open_weapon_shop),
        ]
        for index, (label, on_click) in enumerate(actions):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index),
                    416,
                    CELL_WIDTH,
                    46,
                    label,
                    on_click,
                )
            )

    def _cell_x(self, index):
        return GRID_X + index * (CELL_WIDTH + CELL_GAP)

    def _select_character(self, character):
        self.selected_character = character
        self._build_buttons()

    def _select_weapon(self, weapon):
        self.selected_weapon = weapon
        self._build_buttons()

    def _select_difficulty(self, tier):
        self.selected_difficulty = tier
        self._build_buttons()

    def _start_run(self):
        self.result = (
            self.selected_character,
            self.selected_weapon.weapon_class,
            self.selected_difficulty,
        )
        self.active = False

    def _open_improvements(self):
        if not ImprovementsMenu(self.meta_save).run():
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

    def run(self):
        """Вернуть (персонаж, класс оружия, тир сложности) или None (выход)"""
        super().run()
        return self.result

    def go_back(self):
        """ESC в стартовом меню - выход из приложения"""
        self.active = False
        self.app_running = False
