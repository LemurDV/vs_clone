from abc import ABC, abstractmethod

from assets.cache import get_image


class BaseElement(ABC):
    def __init__(self, name, name_ui, description, image_path=None):
        self.name = name
        self.name_ui = name_ui
        self.description = description
        self.image_path = image_path
        self.image = None
        self.load_image()

    def load_image(self):
        self.image = get_image(self.image_path, (32, 32))

    @abstractmethod
    def apply(self, player):
        pass
