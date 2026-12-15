from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu
from ui.equipment_menu import EquipmentMenu
from ui.skill_tree_menu import SkillTreeMenu


class ImprovementsMenu(ButtonMenu):
    """Улучшения: дерево улучшений и экипировка героев"""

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
                "2 - Экипировка",
                self._open_equipment,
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

    def _open_equipment(self):
        if not EquipmentMenu(self.meta_save).run():
            self.app_running = False
            self.active = False
        self._build_buttons()

    def run(self) -> bool:
        """False - приложение закрывают крестом в подменю"""
        super().run()
        return self.app_running
