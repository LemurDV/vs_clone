from assets.cache import get_image
from meta.characters import CHARACTERS
from meta.weapons import DEFAULT_WEAPON_ID, STARTER_WEAPONS
from settings import ITEM_RARITIES, SCREEN_WIDTH
from ui.button_menu import ButtonMenu
from ui.improvements_menu import ImprovementsMenu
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
GRID_X = SCREEN_WIDTH // 2 - (
    len(DIFFICULTY_OPTIONS) * CELL_WIDTH
    + (len(DIFFICULTY_OPTIONS) - 1) * CELL_GAP
) // 2

# Сетка героев: 2 колонки, 2 ряда, воздух между рядами
CHARACTER_GRID_Y = 150
CHARACTER_ROW_GAP = 12

WEAPON_CELL_WIDTH = 104
WEAPON_CELL_GAP = 8
WEAPONS_X = SCREEN_WIDTH // 2 - (
    len(STARTER_WEAPONS) * WEAPON_CELL_WIDTH
    + (len(STARTER_WEAPONS) - 1) * WEAPON_CELL_GAP
) // 2

# Ряд авторазбора: подпись + переключалки по редкостям
AUTO_SALVAGE_CAPTION_Y = 524
AUTO_SALVAGE_Y = 554
AUTO_SALVAGE_LABELS = {
    "white": "Белое",
    "blue": "Синее",
    "purple": "Фиолетовое",
    "orange": "Оранжевое",
}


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

        # Ряд 1-2: персонажи сеткой 2x2 (портрет; особенности - строкой под сеткой)
        for index, character in enumerate(CHARACTERS):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index % 2),
                    CHARACTER_GRID_Y + (index // 2) * (CELL_HEIGHT + CHARACTER_ROW_GAP),
                    CELL_WIDTH,
                    CELL_HEIGHT,
                    character.name,
                    lambda selected=character: self._select_character(selected),
                    selected=self.selected_character is character,
                    icon=get_image(character.sprite_path, (30, 38)),
                )
            )

        # Ряд 3: все оружия пула; некупленные серые и заблокированы
        for index, weapon in enumerate(STARTER_WEAPONS):
            owned = self.meta_save.is_weapon_owned(weapon.id)
            self.buttons.append(
                self.make_button(
                    WEAPONS_X + index * (WEAPON_CELL_WIDTH + WEAPON_CELL_GAP),
                    282,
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
                356,
                3 * CELL_WIDTH + 2 * CELL_GAP,
                26,
                "СЛОЖНОСТЬ",
                lambda: None,
                disabled=True,
            )
        )

        # Ряд 4: сложность
        for index, (name, tier) in enumerate(DIFFICULTY_OPTIONS):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index),
                    394,
                    CELL_WIDTH,
                    40,
                    name,
                    lambda tier=tier: self._select_difficulty(tier),
                    selected=self.selected_difficulty == tier,
                )
            )

        # Ряд 5: действия
        actions = [
            ("В БОЙ", self._start_run),
            ("Улучшения", self._open_improvements),
            ("Магазин оружий", self._open_weapon_shop),
        ]
        for index, (label, on_click) in enumerate(actions):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index),
                    470,
                    CELL_WIDTH,
                    46,
                    label,
                    on_click,
                )
            )

        # Ряд 6: авторазбор - что разбирать на тряпки сразу при подборе
        self.buttons.append(
            self.make_button(
                GRID_X,
                AUTO_SALVAGE_CAPTION_Y,
                3 * CELL_WIDTH + 2 * CELL_GAP,
                26,
                "АВТОРАЗБОР",
                lambda: None,
                disabled=True,
            )
        )
        for index, rarity in enumerate(ITEM_RARITIES):
            self.buttons.append(
                self.make_button(
                    self._cell_x(index),
                    AUTO_SALVAGE_Y,
                    CELL_WIDTH,
                    28,
                    AUTO_SALVAGE_LABELS[rarity.id],
                    lambda rarity_id=rarity.id: self._toggle_auto_salvage(
                        rarity_id
                    ),
                    selected=rarity.id in self.meta_save.auto_salvage,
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

    def _toggle_auto_salvage(self, rarity_id):
        self.meta_save.toggle_auto_salvage(rarity_id)
        self.meta_save.save()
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

    def draw(self, screen):
        super().draw(screen)
        # Особенности выбранного героя под сеткой портретов
        description = self.small_font.render(
            self.selected_character.description, True, (200, 200, 200)
        )
        screen.blit(
            description,
            (
                SCREEN_WIDTH // 2 - description.get_width() // 2,
                CHARACTER_GRID_Y
                + 2 * CELL_HEIGHT
                + CHARACTER_ROW_GAP
                + 8,
            ),
        )

    def go_back(self):
        """ESC в стартовом меню - выход из приложения"""
        self.active = False
        self.app_running = False
