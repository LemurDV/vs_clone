import pygame

from game import Game
from meta.save import MetaSave
from settings import (
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    tier_reward_multiplier,
)
from ui.game_over_menu import GameOverMenu
from ui.start_menu import StartMenu


def bank_run_results(meta: MetaSave, game: Game, difficulty_tier: int) -> None:
    """Золото и тряпки забега уходят в банк мета-прогрессии
    с множителем выбранной сложности; самоцветы и предметы - как есть"""
    reward = tier_reward_multiplier(difficulty_tier)
    meta.bank_gold(int(game.player.coins * reward))
    meta.bank_materials(
        {
            material_id: int(count * reward)
            for material_id, count in game.player.materials.items()
        }
    )
    meta.bank_gems(game.player.gems)
    meta.bank_items(game.player.run_inventory)
    meta.save()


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

        # Золото и тряпки забега уходят в банк мета-прогрессии
        bank_run_results(meta, game, difficulty_tier)

        if game.player_died:
            if GameOverMenu(meta, game).run() == "quit":
                app_running = False
        elif game.quit_app:
            app_running = False

    pygame.quit()


if __name__ == "__main__":
    main()
