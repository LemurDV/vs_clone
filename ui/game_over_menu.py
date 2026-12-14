import pygame

from settings import SCREEN_WIDTH
from ui.button_menu import ButtonMenu


class GameOverMenu(ButtonMenu):
    """Экран смерти: итоги забега и выбор дальнейших действий"""

    def __init__(self, meta_save, game):
        super().__init__("ЗАБЕГ ОКОНЧЕН")
        self.meta_save = meta_save
        self.game = game
        self.result = "menu"  # "menu" | "quit"
        self.gold_label = f"В банк добавлено: {game.player.coins} золота"
        self._build_buttons()

    def _build_buttons(self):
        self.buttons = [
            self.make_button(
                SCREEN_WIDTH // 2 - 150,
                380,
                300,
                60,
                "В меню",
                self.go_back,
            ),
            self.make_button(
                SCREEN_WIDTH // 2 - 150,
                460,
                300,
                60,
                "Выход из игры",
                self._quit_game,
            ),
        ]

    def _quit_game(self):
        self.result = "quit"
        self.active = False

    def go_back(self):
        """ESC или 'В меню' - вернуться в стартовое меню"""
        self.result = "menu"
        self.active = False

    def draw(self, screen):
        super().draw(screen)
        player = self.game.player
        minutes = self.game.game_time // 60000
        seconds = (self.game.game_time % 60000) // 1000

        lines = [
            f"Время выживания: {minutes:02d}:{seconds:02d}",
            f"Убито врагов: {self.game.enemies_killed}",
            f"Уровень: {player.level}",
            f"Собрано золота: {player.coins}",
        ]
        y = 190
        for line in lines:
            text = self.small_font.render(line, True, (255, 255, 255))
            screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, y))
            y += 30

    def run(self):
        """Вернуть 'quit' если приложение закрываем, иначе 'menu'"""
        super().run()
        return self.result
