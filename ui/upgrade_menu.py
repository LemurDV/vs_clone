import copy

from ui.base_menu import BaseMenu


class UpgradeMenu(BaseMenu):
    def __init__(self, game, on_select=None):
        super().__init__(game, "ВЫБЕРИТЕ УЛУЧШЕНИЕ", on_select=on_select)

    def show(self, options):
        """Показать меню: описание каждой карточки зависит от игрока.

        Описания подставляются в копии апгрейдов: сами апгрейды
        (синглтоны менеджера) не мутируются.
        """
        player = self.game.player
        cards = []
        for upgrade in options:
            card = copy.copy(upgrade)
            card.description = upgrade.get_description_for(player)
            cards.append(card)
        super().show(cards)

    def select_option(self, index):
        if 0 <= index < len(self.options):
            upgrade = self.options[index]
            self.game.player.add_upgrade(upgrade)
            self.hide()
            if self.on_select:
                self.on_select()
            return True
        return False
