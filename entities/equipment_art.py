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


def _draw_shoulders(surface, color, outline):
    """Плечи: наплечники-купола, соединённые воротником"""
    width, height = surface.get_size()
    center_y = int(height * 0.62)
    plate_radius = int(width * 0.22)

    # Купола наплечников слева и справа
    for center_x in (int(width * 0.26), int(width * 0.74)):
        dome_rect = pygame.Rect(0, 0, plate_radius * 2, plate_radius * 2)
        dome_rect.center = (center_x, center_y)
        pygame.draw.ellipse(surface, color, dome_rect)
        pygame.draw.ellipse(surface, outline, dome_rect, 2)

    # Воротник между ними
    collar_rect = pygame.Rect(
        int(width * 0.3), int(height * 0.44), int(width * 0.4), 8
    )
    pygame.draw.rect(surface, color, collar_rect, border_radius=3)
    pygame.draw.rect(surface, outline, collar_rect, 2, border_radius=3)

    # Блики на куполах
    rivet = _lighten(color, 0.7)
    for center_x in (int(width * 0.26), int(width * 0.74)):
        pygame.draw.circle(
            surface, rivet, (center_x, center_y - plate_radius // 3), 2
        )


def _draw_bracers(surface, color, outline):
    """Наручи: два вертикальных наруча с ремешками"""
    width, height = surface.get_size()
    guard_width = int(width * 0.3)
    guard_height = int(height * 0.66)

    for offset in (0.16, 0.54):
        guard_rect = pygame.Rect(
            int(width * offset), int(height * 0.2), guard_width, guard_height
        )
        pygame.draw.rect(surface, color, guard_rect, border_radius=4)
        pygame.draw.rect(surface, outline, guard_rect, 2, border_radius=4)

        # Ремешки поперёк наруча
        strap_color = _lighten(color, 0.6)
        for strap_y in (0.3, 0.62):
            strap_rect = pygame.Rect(
                guard_rect.x, int(guard_rect.y + guard_height * strap_y),
                guard_width, 4,
            )
            pygame.draw.rect(surface, strap_color, strap_rect)


def _draw_boots(surface, color, outline):
    """Обувь: два сапога с голенищем и носком"""
    width, height = surface.get_size()

    for offset in (0.16, 0.54):
        boot_x = int(width * offset)
        boot_width = int(width * 0.3)
        shaft_rect = pygame.Rect(
            boot_x, int(height * 0.12), boot_width, int(height * 0.5)
        )
        pygame.draw.rect(surface, color, shaft_rect, border_radius=3)
        pygame.draw.rect(surface, outline, shaft_rect, 2, border_radius=3)

        # Ступня: выступ вперёд от голенища
        foot_rect = pygame.Rect(
            boot_x, int(height * 0.56), int(boot_width * 1.35), int(height * 0.3)
        )
        pygame.draw.rect(surface, color, foot_rect, border_radius=4)
        pygame.draw.rect(surface, outline, foot_rect, 2, border_radius=4)

        # Манжета сверху голенища
        cuff_rect = pygame.Rect(
            boot_x - 2, int(height * 0.12), boot_width + 4, 5
        )
        pygame.draw.rect(surface, _lighten(color, 0.6), cuff_rect)


def _draw_helmet(surface, color, outline):
    """Шлем: купол с ободом и щелью забрала"""
    width, height = surface.get_size()

    # Купол шлема
    dome_rect = pygame.Rect(0, 0, int(width * 0.62), int(height * 0.6))
    dome_rect.midbottom = (width // 2, int(height * 0.7))
    pygame.draw.ellipse(surface, color, dome_rect)
    pygame.draw.ellipse(surface, outline, dome_rect, 2)

    # Нижний обод
    rim_rect = pygame.Rect(
        int(width * 0.14), int(height * 0.64), int(width * 0.72), 7
    )
    pygame.draw.rect(surface, color, rim_rect, border_radius=3)
    pygame.draw.rect(surface, outline, rim_rect, 2, border_radius=3)

    # Щель забрала
    visor_rect = pygame.Rect(
        int(width * 0.26), int(height * 0.44), int(width * 0.48), 5
    )
    pygame.draw.rect(surface, _lighten(color, 0.75), visor_rect)


def _draw_legs(surface, color, outline):
    """Поножи: две наголенники-пластины с наколенниками"""
    width, height = surface.get_size()

    for offset in (0.16, 0.54):
        guard_rect = pygame.Rect(
            int(width * offset), int(height * 0.24),
            int(width * 0.3), int(height * 0.62),
        )
        pygame.draw.rect(surface, color, guard_rect, border_radius=4)
        pygame.draw.rect(surface, outline, guard_rect, 2, border_radius=4)

        # Наколенник - верхняя шапка пластины
        knee_rect = pygame.Rect(
            guard_rect.x - 2, guard_rect.y - 3,
            guard_rect.width + 4, int(height * 0.2),
        )
        pygame.draw.rect(surface, _lighten(color, 0.5), knee_rect, border_radius=5)
        pygame.draw.rect(surface, outline, knee_rect, 2, border_radius=5)


_DRAWERS = {
    "body": _draw_chest,
    "gloves": _draw_gloves,
    "weapon": _draw_weapon,
    "shoulders": _draw_shoulders,
    "bracers": _draw_bracers,
    "helmet": _draw_helmet,
    "boots": _draw_boots,
    "legs": _draw_legs,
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
