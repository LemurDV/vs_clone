from meta.characters import Character
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu
from ui.character_menu import CharacterMenu
from ui.skill_tree_menu import SkillTreeMenu


class StartMenu(ButtonMenu):
    """Микро-меню перед стартом забега: дерево прокачки и выбор персонажа"""

    def __init__(self, meta_save):
        super().__init__("VAMPIRE SURVIVORS CLONE")
        self.meta_save = meta_save
        self.result: Character | None = None
        self.app_running = True
        self.gold_label = f"Золото: {meta_save.gold}"
        self._build_buttons()

    def _build_buttons(self):
        center_x = SCREEN_WIDTH // 2
        self.buttons = [
            self.make_button(
                center_x - 150,
                200,
                300,
                60,
                "1 - Дерево прокачки",
                self._open_skill_tree,
            ),
            self.make_button(
                center_x - 150,
                280,
                300,
                60,
                "2 - Выбор персонажа",
                self._open_character_menu,
            ),
        ]

    def _open_skill_tree(self):
        if not SkillTreeMenu(self.meta_save).run():
            # Крест окна в подменю - закрываем приложение
            self.app_running = False
            self.active = False
        self.gold_label = f"Золото: {self.meta_save.gold}"

    def _open_character_menu(self):
        menu = CharacterMenu()
        if not menu.run():
            self.app_running = False
            self.active = False
            return
        self.result = menu.result
        if self.result is not None:
            self.active = False

    def run(self):
        """Вернуть выбранного персонажа или None (выход из приложения)"""
        super().run()
        return self.result

    def go_back(self):
        """ESC в стартовом меню - выход из приложения"""
        self.active = False
        self.app_running = False
