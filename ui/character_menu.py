from meta.characters import CHARACTERS
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu


class CharacterMenu(ButtonMenu):
    """Выбор персонажа: стартовое оружие зависит от персонажа"""

    def __init__(self):
        super().__init__("ВЫБОР ПЕРСОНАЖА")
        self.result = None  # Character | None (None - вернулись назад)
        self._build_buttons()

    def _build_buttons(self):
        self.buttons = []

        y = 160
        for character in CHARACTERS:
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - 250,
                    y,
                    500,
                    60,
                    character.name,
                    lambda selected=character: self._select(selected),
                    hint=character.description,
                )
            )
            y += 80

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 100, y + 10, 200, 50, "Назад", self.go_back
            )
        )

    def _select(self, character):
        self.result = character
        self.active = False
