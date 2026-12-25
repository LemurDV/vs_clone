import pygame

from settings import LIGHT_BLUE, ORANGE, PURPLE, RED
from weapons.weapon import WeaponTypes


# Цвет микро-иконки категории оружия
TYPE_COLORS = {
    WeaponTypes.PROJECTILE: ORANGE,
    WeaponTypes.AURA: PURPLE,
    WeaponTypes.MELEE: RED,
    WeaponTypes.BEAM: LIGHT_BLUE,
}


def draw_weapon_type_icon(screen, weapon_type, x, y):
    """Микро-иконка категории оружия (снаряды/ауры/ближний бой/лучи).

    Рисуется в меню прокачки рядом с названием оружия. (x, y) - левый
    верхний угол иконки, размер ~18x18 пикселей.
    """
    color = TYPE_COLORS[weapon_type]
    cx, cy = x + 9, y + 9

    if weapon_type is WeaponTypes.PROJECTILE:
        # Пуля с линиями следа
        pygame.draw.circle(screen, color, (cx + 3, cy), 4)
        pygame.draw.line(screen, color, (cx - 8, cy - 3), (cx - 2, cy - 3), 2)
        pygame.draw.line(screen, color, (cx - 6, cy + 3), (cx - 2, cy + 3), 2)
    elif weapon_type is WeaponTypes.AURA:
        # Кольцо с внутренним пульсирующим кругом
        pygame.draw.circle(screen, color, (cx, cy), 8, 2)
        pygame.draw.circle(screen, color, (cx, cy), 3, 1)
    elif weapon_type is WeaponTypes.MELEE:
        # Дуга замаха с лезвием
        pygame.draw.arc(screen, color, (x, y + 2, 16, 14), -1.0, 1.0, 2)
        pygame.draw.line(screen, color, (x + 2, y + 13), (x + 13, y + 2), 2)
    elif weapon_type is WeaponTypes.BEAM:
        # Луч: точка-эмиттер и расходящаяся линия
        pygame.draw.circle(screen, color, (cx - 6, cy), 2)
        pygame.draw.line(screen, color, (cx - 4, cy), (cx + 8, cy), 2)
