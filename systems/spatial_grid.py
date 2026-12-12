class SpatialGrid:
    """Равномерная сетка для broad-phase поиска сущностей по кругу"""

    def __init__(self, cell_size=64):
        self.cell_size = cell_size
        self.cells = {}

    def rebuild(self, entities):
        """Перестроить сетку по текущим позициям сущностей"""
        self.cells.clear()
        size = self.cell_size
        for entity in entities:
            if not entity.active:
                continue
            cell = (entity.rect.centerx // size, entity.rect.centery // size)
            self.cells.setdefault(cell, []).append(entity)

    def query(self, x, y, radius):
        """Вернуть кандидатов в круге (x, y, radius) без точной проверки коллизий"""
        size = self.cell_size
        x, y, radius = int(x), int(y), int(radius)
        result = []
        min_x = (x - radius) // size
        max_x = (x + radius) // size
        min_y = (y - radius) // size
        max_y = (y + radius) // size
        for cell_x in range(min_x, max_x + 1):
            for cell_y in range(min_y, max_y + 1):
                result.extend(self.cells.get((cell_x, cell_y), ()))
        return result
