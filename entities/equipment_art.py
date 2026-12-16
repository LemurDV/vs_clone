import pygame


SLOT_ICON_SIZE = 40

# Кэш иконок: (slot_id, цвет тира) -> surface
_icons: dict[tuple[str, tuple], pygame.Surface] = {}


def _outline_color(color: tuple) -> tuple:
    return tuple(max(0, channel - 120) for channel in color)


def _lighten(color: tuple, factor: float) -> tuple:
    return tuple(
        min(255, int(channel + (255 - channel) * factor)) for channel in color
    )


def _draw_chest(surface, color, outline):
    """Нагрудник: кираса с вырезом под шею и наплечниками"""
    width, height = surface.get_size()
    body_rect = pygame.Rect(0, 0, int(width * 0.62), int(height * 0.62))
    body_rect.center = (width // 2, int(height * 0.56))

    # Наплечники по бокам сверху
    shoulder_radius = int(width * 0.16)
    pygame.draw.circle(
        surface,
        color,
        (body_rect.left + 2, body_rect.top + 6),
        shoulder_radius,
    )
    pygame.draw.circle(
        surface,
        color,
        (body_rect.right - 2, body_rect.top + 6),
        shoulder_radius,
    )

    # Кираса со срезанными верхними углами (вырез под шею)
    notch = int(body_rect.width * 0.25)
    points = [
        (body_rect.left, body_rect.top + notch),
        (body_rect.left + notch, body_rect.top),
        (body_rect.right - notch, body_rect.top),
        (body_rect.right, body_rect.top + notch),
        (body_rect.right, body_rect.bottom - 4),
        (body_rect.left, body_rect.bottom - 4),
    ]
    pygame.draw.polygon(surface, color, points)

    # Блик и заклёпки
    pygame.draw.polygon(surface, outline, points, 2)
    rivet = _lighten(color, 0.7)
    for offset in (0.3, 0.7):
        x = int(body_rect.x + body_rect.width * offset)
        y = int(body_rect.y + body_rect.height * 0.45)
        pygame.draw.circle(surface, rivet, (x, y), 2)


def _draw_gloves(surface, color, outline):
    """Перчатка: варежка с большим пальцем и манжетой"""
    width, height = surface.get_size()
    palm_rect = pygame.Rect(0, 0, int(width * 0.5), int(height * 0.52))
    palm_rect.midbottom = (width // 2, int(height * 0.74))
    pygame.draw.ellipse(surface, color, palm_rect)

    # Большой палец сбоку
    thumb_rect = pygame.Rect(0, 0, int(width * 0.22), int(height * 0.26))
    thumb_rect.midbottom = (palm_rect.left + 3, palm_rect.centery)
    pygame.draw.ellipse(surface, color, thumb_rect)

    # Манжета
    cuff_rect = pygame.Rect(0, 0, int(width * 0.44), int(height * 0.16))
    cuff_rect.midbottom = (width // 2, height - 4)
    pygame.draw.rect(surface, color, cuff_rect, border_radius=3)

    pygame.draw.ellipse(surface, outline, palm_rect, 2)
    pygame.draw.rect(surface, outline, cuff_rect, 2, border_radius=3)


def _draw_weapon(surface, color, outline):
    """Оружие: меч - лезвие, гарда, рукоять с навершием"""
    width, height = surface.get_size()
    center_x = width // 2

    # Лезвие: узкий ромб вытянутый вверх
    blade = [
        (center_x, 3),
        (center_x + 5, int(height * 0.52)),
        (center_x, int(height * 0.6)),
        (center_x - 5, int(height * 0.52)),
    ]
    pygame.draw.polygon(surface, color, blade)
    pygame.draw.polygon(surface, outline, blade, 1)

    # Гарда и рукоять
    guard_rect = pygame.Rect(center_x - 10, int(height * 0.6), 20, 5)
    pygame.draw.rect(surface, outline, guard_rect, border_radius=2)

    grip_rect = pygame.Rect(center_x - 3, int(height * 0.65), 6, int(height * 0.22))
    pygame.draw.rect(surface, outline, grip_rect, border_radius=2)

    pygame.draw.circle(
        surface, outline, (center_x, int(height * 0.9)), 4
    )


_DRAWERS = {
    "body": _draw_chest,
    "gloves": _draw_gloves,
    "weapon": _draw_weapon,
}


def get_equipment_icon(slot_id: str, color: tuple) -> pygame.Surface:
    """Иконка слота экипировки в цвете текущего тира (кэшируется)"""
    key = (slot_id, color)
    icon = _icons.get(key)
    if icon is not None:
        return icon

    size = (SLOT_ICON_SIZE, SLOT_ICON_SIZE)
    icon = pygame.Surface(size, pygame.SRCALPHA)
    drawer = _DRAWERS.get(slot_id)
    if drawer:
        drawer(icon, color, _outline_color(color))

    _icons[key] = icon
    return icon
