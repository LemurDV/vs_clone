from unittest.mock import MagicMock

import pygame

from entities.loot.power_orb import PowerOrb
from game import Game
from settings import SCREEN_HEIGHT, SCREEN_WIDTH


def make_hud_with_recording_font(game):
    """HUD с подменным шрифтом: рендер пишет вызовы, возвращает Surface"""
    hud = game.hud
    recorder = MagicMock()
    recorder.render.side_effect = (
        lambda text, color, *args, **kwargs: pygame.Surface((1, 1))
    )
    hud.font = recorder
    return hud, recorder


def rendered_texts(recorder):
    return [call.args[0] for call in recorder.render.call_args_list]


def test_level_is_next_to_health():
    game = Game()
    hud, recorder = make_hud_with_recording_font(game)

    hud.draw_player_stats()

    texts = rendered_texts(recorder)
    assert f"{game.player.health}/{game.player.max_health}" in texts
    assert f"Ур. {game.player.level}" in texts
    # Старая отдельная строка уровня ушла
    assert not any(text.startswith("Уровень") for text in texts)


def test_active_buffs_are_drawn_with_timers():
    game = Game()
    player = game.player
    player.buffs.activate(
        PowerOrb(0, 0, "power").orb_type, game_time=0
    )
    player.buffs.activate(
        PowerOrb(0, 0, "haste").orb_type, game_time=5_000
    )
    game.game_time = 12_000
    hud, recorder = make_hud_with_recording_font(game)

    hud.draw_active_buffs()

    texts = rendered_texts(recorder)
    # Сортировка по остатку: сила (18с) истекает раньше ярости (23с)
    assert texts == ["Сфера силы 18с", "Сфера ярости 23с"]


def test_no_buff_indicators_without_buffs():
    game = Game()
    hud, recorder = make_hud_with_recording_font(game)

    hud.draw_active_buffs()

    assert rendered_texts(recorder) == []


def test_instant_orbs_are_not_shown():
    game = Game()
    hud, recorder = make_hud_with_recording_font(game)
    # Магнетизм - мгновенная сфера: баффа не создаёт, HUD пуст
    PowerOrb(0, 0, "magnetism").apply(game.player, game)

    hud.draw_active_buffs()

    assert rendered_texts(recorder) == []


def test_hud_draws_full_ui_with_buffs_smoke():
    game = Game()
    PowerOrb(400, 300, "speed").apply(game.player, game)

    # Полная отрисовка HUD не падает (dummy-экран)
    game.hud.draw_ui()
    assert pygame.display.get_surface().get_size() == (
        SCREEN_WIDTH,
        SCREEN_HEIGHT,
    )
