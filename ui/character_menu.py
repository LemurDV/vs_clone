from meta.characters import CHARACTERS
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu


class CharacterMenu(ButtonMenu):
    """Начало игры: выбор персонажа, затем стартового оружия"""

    def __init__(self):
        super().__init__("НАЧАЛО ИГРЫ")
        self.result = None  # Character | None (None - вернулись назад)
        self._build_buttons()

    def _build_buttons(self):
        self.buttons = []

        y = 160
        for character in CHARACTERS:
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - 200,
                    y,
                    400,
                    48,
                    character.name,
                    lambda selected=character: self._select(selected),
                    hint=character.description,
                )
            )
            y += 70

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 70, y + 10, 140, 40, "Назад", self.go_back
            )
        )

    def _select(self, character):
        self.result = character
        self.active = False
