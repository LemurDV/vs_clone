from entities.popup_text import PopupText
from settings import RED


class DamageText(PopupText):
    def __init__(self, x, y, damage, color=RED, is_critical=False):
        super().__init__(
            x=x,
            y=y,
            # Крит помечается восклицательным знаком: "30!"
            text=f"{damage}!" if is_critical else damage,
            color=color,
            is_critical=is_critical,
        )
