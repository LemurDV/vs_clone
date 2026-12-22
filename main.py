import pygame

from game import Game
from meta.save import MetaSave
from settings import SCREEN_HEIGHT, SCREEN_WIDTH
from ui.game_over_menu import GameOverMenu
from ui.start_menu import StartMenu


def main():
    """Основная функция"""
    pygame.init()
    # Окно создаётся до меню: меню рисуется в него до первого забега
    pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Vampire Survivors Clone")

    meta = MetaSave()
    app_running = True

    while app_running:
        # Микро-меню перед стартом: дерево прокачки / начало игры
        loadout = StartMenu(meta).run()
        if loadout is None:
            break
        character, weapon_class, difficulty_tier = loadout

        # Забег: до смерти игрока или выхода в меню по ESC
        game = Game(
            character=character,
            weapon_class=weapon_class,
            difficulty_tier=difficulty_tier,
            meta_save=meta,
        )
        game.run()

        # Золото и материалы забега уходят в общий банк мета-прогрессии
        meta.bank_gold(game.player.coins)
        meta.bank_materials(game.player.materials)
        meta.bank_gems(game.player.gems)
        meta.bank_items(game.player.run_inventory)
        meta.save()

        if game.player_died:
            if GameOverMenu(meta, game).run() == "quit":
                app_running = False
        elif game.quit_app:
            app_running = False

    pygame.quit()


if __name__ == "__main__":
    main()
