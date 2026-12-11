from ui.base_menu import BaseMenu


class ElementMenu(BaseMenu):
    def __init__(self, game, on_select=None):
        super().__init__(game, "ВЫБЕРИТЕ ЭЛЕМЕНТ", on_select=on_select)

    def select_option(self, index):
        if 0 <= index < len(self.options):
            element = self.options[index]
            self.game.player.add_element(element)
            self.game.element_manager.remove_selected_element(element)
            self.hide()
            if self.on_select:
                self.on_select()
            return True
        return False
