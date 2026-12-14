import os
import sys


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest


@pytest.fixture(scope="session", autouse=True)
def pygame_setup():
    """Инициализация pygame один раз на всю сессию тестов"""
    import pygame

    pygame.init()
    pygame.font.init()
    pygame.display.set_mode((800, 600))
    yield
