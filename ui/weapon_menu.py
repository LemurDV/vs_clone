from meta.weapons import STARTER_WEAPONS
from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu


class WeaponMenu(ButtonMenu):
    """Выбор стартового оружия: купленное выбирается, остальное можно купить"""

    def __init__(self, meta_save):
        super().__init__("СТАРТОВОЕ ОРУЖИЕ")
        self.meta_save = meta_save
        self.result = None  # weapon_class | None (None - вернулись назад)
        self._build_buttons()

    def _build_buttons(self):
        self.buttons = []

        y = 140
        for weapon in STARTER_WEAPONS:
            if self.meta_save.is_weapon_owned(weapon.id):
                label, hint = weapon.name, "Выбрать стартовым"
                on_click = lambda selected=weapon: self._select(selected)  # noqa: E731
                disabled = False
            else:
                affordable = self.meta_save.gold >= weapon.cost
                label = f"{weapon.name} - {weapon.cost} золота"
                hint = "Купить" if affordable else "Не хватает золота"
                on_click = lambda buy=weapon: self._buy(buy)  # noqa: E731
                disabled = not affordable

            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - 200,
                    y,
                    400,
                    40,
                    label,
                    on_click,
                    disabled=disabled,
                    hint=hint,
                )
            )
            y += 52

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - 70, y + 12, 140, 36, "Назад", self.go_back
            )
        )
        self.gold_label = f"Золото: {self.meta_save.gold}"

    def _select(self, weapon):
        self.result = weapon.weapon_class
        self.active = False

    def _buy(self, weapon):
        if self.meta_save.buy_weapon(weapon.id):
            self.meta_save.save()
            self._build_buttons()
