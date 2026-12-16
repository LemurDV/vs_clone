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

        y = 170
        for character in CHARACTERS:
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - 180,
                    y,
                    360,
                    44,
                    character.name,
                    lambda selected=character: self._select(selected),
                    hint=character.description,
                )
            )
            y += 58

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 70, y + 12, 140, 36, "Назад", self.go_back
            )
        )

    def _select(self, character):
        self.result = character
        self.active = False
