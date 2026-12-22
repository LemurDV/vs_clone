from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu
from ui.inventory_menu import InventoryMenu
from ui.skill_tree_menu import SkillTreeMenu


class ImprovementsMenu(ButtonMenu):
    """Улучшения: дерево улучшений и инвентарь героев"""

    def __init__(self, meta_save):
        super().__init__("УЛУЧШЕНИЯ")
        self.meta_save = meta_save
        self.app_running = True
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = f"Золото: {self.meta_save.gold}"
        self.buttons = [
            self.make_button(
                SCREEN_WIDTH // 2 - 180,
                170,
                360,
                44,
                "1 - Дерево улучшений",
                self._open_skill_tree,
            ),
            self.make_button(
                SCREEN_WIDTH // 2 - 180,
                228,
                360,
                44,
                "2 - Инвентарь",
                self._open_inventory,
            ),
            self.make_button(
                SCREEN_WIDTH // 2 - 70,
                300,
                140,
                36,
                "Назад",
                self.go_back,
            ),
        ]

    def _open_skill_tree(self):
        if not SkillTreeMenu(self.meta_save).run():
            # Крест окна в подменю - закрываем приложение
            self.app_running = False
            self.active = False
        self._build_buttons()

    def _open_inventory(self):
        if not InventoryMenu(self.meta_save).run():
            self.app_running = False
            self.active = False
        self._build_buttons()

    def run(self) -> bool:
        """False - приложение закрывают крестом в подменю"""
        super().run()
        return self.app_running
