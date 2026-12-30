from meta.equipment import ARMOR_MATERIALS
from settings import (
    MATERIAL_SYNTHESIS_CHAIN,
    MATERIAL_SYNTHESIS_RATE,
    SCREEN_WIDTH,
)
from ui.button_menu import ButtonMenu


# Сетка меню: два столбца кнопок на шаг цепочки (одиночный + пакет)
ROW_WIDTH = 240
ROW_HEIGHT = 40
ROW_STEP = 52
FIRST_Y = 160

# Кнопка «Назад» под сеткой шагов
BACK_Y = FIRST_Y + len(MATERIAL_SYNTHESIS_CHAIN) * ROW_STEP + 8


class MaterialSynthesisMenu(ButtonMenu):
    """Синтез тряпок: 5 нижних качеств → 1 верхнее (D3-куб).

    На каждый шаг цепочки две кнопки: одиночный обмен («5 белых →
    1 синих») и пакетный «Всё (×N)» - сплавить всё, на что хватает.
    Легендарные тряпки - вершина цепочки и не конвертируются.
    """

    def __init__(self, meta_save):
        super().__init__("СИНТЕЗ ТРЯПОК")
        self.meta_save = meta_save
        self._build_buttons()

    def _build_buttons(self):
        self.gold_label = self._materials_label()
        self.buttons = []

        for index, (lower_id, upper_id) in enumerate(
            MATERIAL_SYNTHESIS_CHAIN.items()
        ):
            y = FIRST_Y + index * ROW_STEP
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 - ROW_WIDTH - 8,
                    y,
                    ROW_WIDTH,
                    ROW_HEIGHT,
                    self._exchange_label(lower_id, upper_id),
                    lambda lower=lower_id: self._synthesize(lower, 1),
                    disabled=not self._can_synthesize(lower_id),
                    small=True,
                )
            )
            batch = self._batch_count(lower_id)
            self.buttons.append(
                self.make_button(
                    SCREEN_WIDTH // 2 + 8,
                    y,
                    ROW_WIDTH,
                    ROW_HEIGHT,
                    f"Всё (×{batch})",
                    # times - дефолт аргумента: иначе все пакетные кнопки
                    # делят batch последней итерации цикла (позднее
                    # связывание) и конвертируют не то
                    lambda lower=lower_id, times=max(1, batch): (
                        self._synthesize(lower, times)
                    ),
                    disabled=batch < 1,
                    small=True,
                )
            )

        self.buttons.append(
            self.make_button(
                SCREEN_WIDTH // 2 - ROW_WIDTH - 8,
                BACK_Y,
                ROW_WIDTH * 2 + 16,
                ROW_HEIGHT,
                "Назад",
                self.go_back,
            )
        )

    def _materials_label(self) -> str:
        parts = [
            f"{material.name}: {self.meta_save.materials.get(material.id, 0)}"
            for material in ARMOR_MATERIALS.values()
        ]
        return " | ".join(parts)

    def _exchange_label(self, lower_id: str, upper_id: str) -> str:
        lower = ARMOR_MATERIALS[lower_id]
        upper = ARMOR_MATERIALS[upper_id]
        # ASCII-стрелка: глифа «→» в игровом шрифте нет (квадрат-заглушка)
        return (
            f"{MATERIAL_SYNTHESIS_RATE} {lower.short_name}"
            f" -> 1 {upper.short_name}"
        )

    def _can_synthesize(self, material_id: str) -> bool:
        return (
            self.meta_save.materials.get(material_id, 0)
            >= MATERIAL_SYNTHESIS_RATE
        )

    def _batch_count(self, material_id: str) -> int:
        """Сколько обменов «Всё» можно сделать из текущего баланса"""
        return (
            self.meta_save.materials.get(material_id, 0)
            // MATERIAL_SYNTHESIS_RATE
        )

    def _synthesize(self, material_id: str, times: int):
        self.meta_save.synthesize_material(material_id, times)
        self.meta_save.save()
        self._build_buttons()
