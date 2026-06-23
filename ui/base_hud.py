import pygame

from settings import WHITE, YELLOW


class BaseHud:
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 20)
        self.heart_image = pygame.image.load(
            "assets/stats/heart.png"
        ).convert_alpha()
        self.heart_image = pygame.transform.scale(self.heart_image, (20, 20))

    def draw_ui(self):
        self.screen = self.game.screen
        self.draw_player_stats()
        self.draw_enemy_stats()
        self.draw_time()
        self.draw_run_progress()
        self.draw_controls()
        self.draw_weapon_stats()
        self.draw_pause_indicator()

    def draw_player_stats(self):
        player = self.game.player
        self._draw_panel(8, 8, 245, 92)

        self.screen.blit(self.heart_image, (18, 18))
        health_text = self.font.render(
            f"{player.health}/{player.max_health}", True, WHITE
        )
        self.screen.blit(health_text, (45, 17))
        self._draw_bar(18, 43, 215, 12, player.health, player.max_health)

        exp_needed = max(1, player.experience_needed)
        level_text = self.font.render(f"Уровень {player.level}", True, WHITE)
        exp_text = self.small_font.render(
            f"Опыт {player.experience}/{exp_needed}", True, WHITE
        )
        self.screen.blit(level_text, (18, 62))
        self.screen.blit(exp_text, (118, 64))
        self._draw_bar(
            18,
            84,
            215,
            8,
            player.experience,
            exp_needed,
            fill=(70, 160, 255),
        )

    def draw_enemy_stats(self):
        enemies_text = self.font.render(
            f"Враги: {len(self.game.enemy_manager.enemies)} | Убито: {self.game.enemies_killed}",
            True,
            WHITE,
        )
        self.screen.blit(enemies_text, (16, 108))

        coins_text = self.font.render(
            f"Монеты: {self.game.player.coins}", True, (255, 220, 90)
        )
        self.screen.blit(coins_text, (16, 132))

    def draw_time(self):
        screen_width = self.screen.get_width()
        minutes = self.game.game_time // 60000
        seconds = (self.game.game_time % 60000) // 1000
        time_text = self.font.render(f"{minutes:02d}:{seconds:02d}", True, WHITE)
        self._draw_panel(screen_width - 120, 8, 104, 36)
        self.screen.blit(time_text, (screen_width - 88, 17))

    def draw_run_progress(self):
        screen_width = self.screen.get_width()
        x = screen_width - 220
        y = 52
        width = 204
        height = 54
        remaining = self.game.get_run_remaining_time()
        progress = self.game.get_run_progress()
        minutes = remaining // 60000
        seconds = (remaining % 60000) // 1000

        self._draw_panel(x, y, width, height)
        title = self.small_font.render(
            f"Осталось {minutes:02d}:{seconds:02d}", True, WHITE
        )
        self.screen.blit(title, (x + 10, y + 8))
        self._draw_bar(
            x + 10,
            y + 32,
            width - 20,
            10,
            progress,
            1,
            fill=(255, 210, 80),
        )

    def draw_controls(self):
        if not getattr(self.game, "show_hints", True):
            return
        if self.game.game_paused or self.game.manual_paused or self.game.game_over:
            return

        screen_width = self.screen.get_width()
        screen_height = self.screen.get_height()
        controls = self.small_font.render(
            "WASD/стрелки - движение | L - элемент | P - пауза | ESC - выход",
            True,
            WHITE,
        )
        self.screen.blit(
            controls,
            (
                screen_width // 2 - controls.get_width() // 2,
                screen_height - 28,
            ),
        )

    def draw_weapon_stats(self):
        y_pos = 166
        for weapon in self.game.player.weapons.values():
            name = getattr(weapon, "name_ui", weapon.name)
            weapon_text = self.small_font.render(
                f"{name}  Ур. {weapon.level}/{weapon.max_level}", True, WHITE
            )
            self.screen.blit(weapon_text, (16, y_pos))
            y_pos += 22

    def draw_pause_indicator(self):
        if self.game.game_paused:
            screen_width = self.screen.get_width()
            pause_text = self.font.render("Выбор улучшения", True, YELLOW)
            self.screen.blit(
                pause_text,
                (screen_width // 2 - pause_text.get_width() // 2, 18),
            )

    def _draw_panel(self, x, y, width, height):
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        surface.fill((0, 0, 0, 140))
        self.screen.blit(surface, (x, y))
        pygame.draw.rect(self.screen, (255, 255, 255, 70), (x, y, width, height), 1)

    def _draw_bar(
        self,
        x,
        y,
        width,
        height,
        value,
        max_value,
        fill=(80, 220, 90),
    ):
        pygame.draw.rect(self.screen, (55, 55, 55), (x, y, width, height))
        ratio = max(0, min(1, value / max_value))
        pygame.draw.rect(
            self.screen, fill, (x, y, int(width * ratio), height)
        )
        pygame.draw.rect(self.screen, (255, 255, 255), (x, y, width, height), 1)
