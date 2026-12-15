import pygame


# Кэш загруженных изображений: (path, size) -> Surface
_image_cache: dict = {}


def get_image(path: str, size: tuple | None = None):
    """Загрузить изображение с диска один раз и закэшировать.

    Все спрайты должны грузиться только через эту функцию:
    image.load + convert_alpha на каждый экземпляр сущности
    убивает производительность при частом спавне.
    """
    key = (path, size)
    image = _image_cache.get(key)
    if image is None:
        image = pygame.image.load(path).convert_alpha()
        if size:
            image = pygame.transform.scale(image, size)
        _image_cache[key] = image
    return image
