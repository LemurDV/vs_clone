from settings import SCREEN_HEIGHT, SCREEN_WIDTH


class Camera:
    """Камера: левый верхний угол видимой области мира.

    Мир бесконечный, все сущности хранят мировые координаты,
    отрисовка применяется через apply().
    """

    def __init__(self):
        self.x = 0
        self.y = 0

    def follow(self, target_rect):
        """Центрировать камеру на цели (игроке)"""
        self.x = target_rect.centerx - SCREEN_WIDTH // 2
        self.y = target_rect.centery - SCREEN_HEIGHT // 2

    def apply(self, rect):
        """Перевести мировую позицию в экранные координаты"""
        return rect.move(-self.x, -self.y)

    def apply_point(self, x, y):
        """Перевести мировую точку в экранные координаты"""
        return (x - self.x, y - self.y)
