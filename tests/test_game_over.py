import pygame

from game import Game
from meta.characters import CHARACTERS
from meta.save import MetaSave
from ui.game_over_menu import GameOverMenu


def test_run_reports_player_death(tmp_path):
    game = Game(
        character=CHARACTERS[0], meta_save=MetaSave(str(tmp_path / "s.json"))
    )
    game.player.take_damage(10**9)

    assert not game.player.active
    game.run()
    assert game.player_died


def test_death_screen_shows_stats_and_buttons(tmp_path):
    meta = MetaSave(str(tmp_path / "s.json"))
    game = Game(character=CHARACTERS[0], meta_save=meta)
    game.game_time = 90_000
    game.enemies_killed = 42
    game.player.coins = 77

    menu = GameOverMenu(meta, game)
    menu.draw(pygame.display.get_surface())

    assert len(menu.buttons) == 2
    assert meta.gold == 0  # банк происходит в main, не в меню


def test_death_screen_buttons(tmp_path):
    meta = MetaSave(str(tmp_path / "s.json"))
    game = Game(character=CHARACTERS[0], meta_save=meta)
    menu = GameOverMenu(meta, game)

    # Кнопка "В меню" - закрыть экран
    menu.buttons[0].on_click()
    assert menu.result == "menu" and not menu.active

    # ESC тоже ведёт в меню
    menu.active = True
    menu.go_back()
    assert menu.result == "menu"

    # Кнопка "Выход" - закрыть приложение
    menu.active = True
    menu._quit_game()
    assert menu.result == "quit"
