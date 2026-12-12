from meta.tree import META_UPGRADES
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu


class SkillTreeMenu(ButtonMenu):
    """Дерево прокачки: покупка улучшений за накопленное золото"""

    def __init__(self, meta_save):
        super().__init__("ДЕРЕВО ПРОКАЧКИ")
        self.meta_save = meta_save
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = f"Золото: {self.meta_save.gold}"
        self.buttons = []

        y = 160
        for upgrade in META_UPGRADES:
            self.buttons.append(self._make_upgrade_button(upgrade, y))
            y += 90

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 100, y + 20, 200, 50, "Назад", self.go_back
            )
        )

    def _make_upgrade_button(self, upgrade, y):
        level = self.meta_save.meta_level(upgrade.id)
        label = f"{upgrade.name}: ур. {level}/{upgrade.max_level}"
        hint = f"{upgrade.description} ({upgrade.format_per_level()})"

        if level >= upgrade.max_level:
            label += " - МАКС"
            disabled = True
        else:
            label += f" | Цена: {self.meta_save.meta_cost(upgrade.id)} зол."
            disabled = not self.meta_save.can_buy(upgrade.id)

        return self.make_button(
            SCREEN_WIDTH // 2 - 250,
            y,
            500,
            70,
            label,
            lambda upgrade_id=upgrade.id: self._buy(upgrade_id),
            disabled=disabled,
            hint=hint,
        )

    def _buy(self, upgrade_id):
        if self.meta_save.buy(upgrade_id):
            self.meta_save.save()
            self._build_buttons()
