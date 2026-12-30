import math

import pygame

from assets.cache import get_image
from entities.enemy_rarity import ELITE_RARITIES
from settings import (
    DEBUG_ELITE_ARROW,
    DEBUG_ELITE_ARROW_RADIUS,
    DEBUG_ELITE_ARROW_SIZE,
    LOOT_NOTIFICATION_MAX,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WEAPON_ICONS,
    WHITE,
    XP_BAR,
    YELLOW,
)


class BaseHud:
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.font = pygame.font.Font(None, 24)
        self.tiny_font = pygame.font.Font(None, 14)
        self.heart_image = get_image("assets/stats/heart.png", (20, 20))

    def draw_ui(self):
        """Отрисовка интерфейса"""
        self.draw_xp_bar()
        self.draw_player_stats()
        self.draw_active_buffs()
        self.draw_loot_notifications()
        self.draw_time()
        self.draw_event_warning()
        self.draw_controls()
        self.draw_inventory_panel()
        self.draw_player_attributes()
        self.draw_elite_bar()
        self.draw_elite_arrow()
        self.draw_pause_indicator()

    def draw_elite_arrow(self):
        """Отладка на время разработки: стрелка к ближайшей элите.

        Камера держит игрока в центре экрана, поэтому стрелка рисуется
        на окружности вокруг центра экрана в направлении ближайшей
        элиты. Цвет - редкость элиты, rarity видно не глядя на карту.
        """
        if not DEBUG_ELITE_ARROW:
            return

        player = self.game.player
        elites = [
            enemy
            for enemy in self.game.enemy_manager.enemies
            if enemy.is_elite
        ]
        if not elites:
            return

        nearest = min(elites, key=lambda enemy: enemy.distance_to(player))
        dx = nearest.rect.centerx - player.rect.centerx
        dy = nearest.rect.centery - player.rect.centery
        angle = math.atan2(dy, dx)
        color = ELITE_RARITIES[nearest.rarity].color

        center_x = SCREEN_WIDTH // 2
        center_y = SCREEN_HEIGHT // 2
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        tip = (
            center_x + cos_a * DEBUG_ELITE_ARROW_RADIUS,
            center_y + sin_a * DEBUG_ELITE_ARROW_RADIUS,
        )
        base_x = center_x + cos_a * (DEBUG_ELITE_ARROW_RADIUS - DEBUG_ELITE_ARROW_SIZE)
        base_y = center_y + sin_a * (DEBUG_ELITE_ARROW_RADIUS - DEBUG_ELITE_ARROW_SIZE)
        perpendicular_x = -sin_a
        perpendicular_y = cos_a
        half_base = DEBUG_ELITE_ARROW_SIZE * 0.6
        points = [
            tip,
            (base_x + perpendicular_x * half_base, base_y + perpendicular_y * half_base),
            (base_x - perpendicular_x * half_base, base_y - perpendicular_y * half_base),
        ]
        pygame.draw.polygon(self.screen, color, points)

    def draw_xp_bar(self):
        """Полоска опыта во всю ширину экрана в самом верху"""
        player = self.game.player
        progress = min(1.0, player.experience / player.experience_needed)

        bar_rect = pygame.Rect(0, 0, SCREEN_WIDTH, 6)
        pygame.draw.rect(self.screen, (40, 40, 40), bar_rect)
        if progress > 0:
            fill_width = int(SCREEN_WIDTH * progress)
            pygame.draw.rect(self.screen, XP_BAR, (0, 0, fill_width, 6))

    def draw_player_stats(self):
        """Отрисовка статистики игрока"""
        # Здоровье
        self.screen.blit(self.heart_image, (10, 10))
        health_text = self.font.render(
            f"{self.game.player.health}/{self.game.player.max_health}",
            True,
            WHITE,
        )
        self.screen.blit(health_text, (35, 10))

        # Уровень героя приклеен справа от полоски здоровья
        level_text = self.font.render(
            f"Ур. {self.game.player.level}", True, WHITE
        )
        level_x = 35 + health_text.get_width() + 10
        self.screen.blit(level_text, (level_x, 10))

        coins_text = self.font.render(f"{self.game.player.coins}", True, WHITE)
        self.screen.blit(coins_text, (10, 30))

    def draw_active_buffs(self):
        """Индикаторы активных баффов сфер силы.

        На месте строки «Врагов/Убито/Сложность»: цветной квадрат сферы,
        название и остаток секунд; мгновенные сферы не показываются.
        """
        game_time = self.game.game_time
        buffs = sorted(
            self.game.player.buffs.active,
            key=lambda buff: buff.remaining_ms(game_time),
        )
        if not buffs:
            return

        y = 70
        for buff in buffs:
            seconds = buff.remaining_ms(game_time) // 1000
            pygame.draw.rect(
                self.screen,
                buff.orb.color,
                (10, y + 3, 14, 14),
            )
            text = self.font.render(
                f"{buff.orb.name} {seconds}с", True, WHITE
            )
            self.screen.blit(text, (30, y))
            y += 20

    def draw_loot_notifications(self):
        """Лут-фид слева чуть ниже статов: иконка и название предмета.

        Каждая поднятая вещь горит вдвое дольше всплывающего текста
        над головой и затухает в последнюю секунду.
        """
        current_time = pygame.time.get_ticks()
        notifications = self.game.loot_notifications[-LOOT_NOTIFICATION_MAX:]

        # Фид начинается под колонкой индикаторов баффов (шаг 20px)
        y = 95 + 20 * len(self.game.player.buffs.active)
        for notification in notifications:
            text = self.font.render(notification.text, True, notification.color)
            width = 4 + 20 + 6 + text.get_width() + 8
            row = pygame.Surface((width, 24), pygame.SRCALPHA)
            row.fill((0, 0, 0, 150))
            pygame.draw.rect(row, (255, 255, 255, 60), row.get_rect(), 1)
            row.blit(notification.icon, (4, 2))
            row.blit(text, (4 + 20 + 6, 5))
            row.set_alpha(notification.alpha(current_time))
            self.screen.blit(row, (10, y))
            y += 28

    def draw_time(self):
        """Отрисовка времени игры"""
        minutes = self.game.game_time // 60000
        seconds = (self.game.game_time % 60000) // 1000
        time_text = self.font.render(
            f"Время: {minutes:02d}:{seconds:02d}", True, WHITE
        )
        self.screen.blit(
            time_text,
            (
                SCREEN_WIDTH // 2 - time_text.get_width() // 2,
                SCREEN_HEIGHT - 30,
            ),
        )

    def draw_event_warning(self):
        """Мигающий баннер волны/события под таймером (динамика рана)"""
        current_time = pygame.time.get_ticks()
        text = self.game.run_events.active_warning(current_time)
        if not text:
            return

        # Мигание: баннер виден через кадр по полсекунды
        if (current_time // 250) % 2 == 0:
            return

        banner_font = pygame.font.Font(None, 48)
        banner = banner_font.render(text, True, (255, 80, 80))
        self.screen.blit(
            banner,
            (
                SCREEN_WIDTH // 2 - banner.get_width() // 2,
                SCREEN_HEIGHT - 70,
            ),
        )

    def draw_controls(self):
        """Отрисовка инструкций управления"""
        if not self.game.game_paused:
            controls = self.font.render(
                "WASD - движение | ESC - выход", True, WHITE
            )
            self.screen.blit(
                controls,
                (10, SCREEN_HEIGHT - 30),
            )

    def draw_inventory_panel(self):
        """Табличка с иконками оружий и пассивок вверху по центру.

        Фиксированная сетка 6x2: первая строка - оружия, вторая -
        пассивки. Пустые слоты показываются контуром.
        """
        icon_size = 24
        gap = 4
        padding = 6
        columns = 6  # слоты: 6 оружий / 6 пассивок

        weapon_icons = [
            (
                get_image(WEAPON_ICONS[weapon.name], (icon_size, icon_size)),
                weapon.level,
            )
            for weapon in self.game.player.weapons.values()
            if weapon.name in WEAPON_ICONS
        ]

        # Уровень пассивки - сколько раз она была взята в забеге
        passive_levels = {}  # тип улучшения -> (путь иконки, уровень)
        for upgrade in self.game.player.upgrades:
            if upgrade.weapon_name is not None:
                continue
            path, level = passive_levels.get(type(upgrade), (upgrade.image_path, 0))
            passive_levels[type(upgrade)] = (path, level + 1)
        passive_icons = [
            (get_image(path, (icon_size, icon_size)), level)
            for path, level in passive_levels.values()
        ]

        width = columns * (icon_size + gap) - gap + padding * 2
        height = 2 * (icon_size + gap) - gap + padding * 2

        panel = pygame.Surface((width, height), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 150))
        pygame.draw.rect(panel, (255, 255, 255, 60), panel.get_rect(), 1)

        def draw_icon_row(entries, y):
            for slot in range(columns):
                x = padding + slot * (icon_size + gap)
                cell = pygame.Rect(x, y, icon_size, icon_size)
                if slot < len(entries):
                    icon, level = entries[slot]
                    panel.blit(icon, cell)
                    if level:
                        badge = self.tiny_font.render(str(level), True, YELLOW)
                        shadow = self.tiny_font.render(str(level), True, (0, 0, 0))
                        badge_x = cell.right - badge.get_width() - 1
                        badge_y = cell.bottom - badge.get_height() - 1
                        panel.blit(shadow, (badge_x + 1, badge_y + 1))
                        panel.blit(badge, (badge_x, badge_y))
                else:
                    pygame.draw.rect(panel, (255, 255, 255, 30), cell, 1)

        draw_icon_row(weapon_icons, padding)
        draw_icon_row(passive_icons, padding + icon_size + gap)

        position = ((SCREEN_WIDTH - width) // 2, 8)
        self.screen.blit(panel, position)

    def draw_player_attributes(self):
        """Базовые статы игрока в правом верхнем углу"""
        player = self.game.player
        attributes = [
            f"Урон: {player.base_damage}",
            f"Крит. шанс: {int(player.critical_chance * 100)}%",
            f"Крит. урон: x{player.critical_damage:.1f}",
            f"Вампиризм: {player.vampire}",
            f"Скорость: {player.speed:.1f}",
        ]

        y = 10
        for attribute in attributes:
            text = self.font.render(attribute, True, WHITE)
            self.screen.blit(text, (SCREEN_WIDTH - 10 - text.get_width(), y))
            y += 20

    def draw_pause_indicator(self):
        """Отрисовка индикатора паузы"""
        if self.game.game_paused:
            pause_text = self.font.render(
                "ПАУЗА: Выбор улучшения", True, YELLOW
            )
            self.screen.blit(
                pause_text,
                (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, 20),
            )

    def draw_elite_bar(self):
        """Полоска элитного врага сверху по центру (как в Diablo III).

        Показывается, когда элита агрится на игрока: сгенерированное имя
        (аффиксы + тип, например "Огненный-Быстрый Слизень") цвета
        редкости + её здоровье.
        """
        elite = next(
            (
                enemy
                for enemy in self.game.enemy_manager.enemies
                if enemy.is_elite and enemy.aggressive
            ),
            None,
        )
        if elite is None:
            return

        profile = ELITE_RARITIES[elite.rarity]

        name_text = self.font.render(elite.display_name, True, profile.color)
        name_y = 78
        self.screen.blit(
            name_text,
            (SCREEN_WIDTH // 2 - name_text.get_width() // 2, name_y),
        )

        bar_width = 300
        bar_height = 10
        bar_rect = pygame.Rect(
            SCREEN_WIDTH // 2 - bar_width // 2,
            name_y + 20,
            bar_width,
            bar_height,
        )
        pygame.draw.rect(self.screen, (40, 40, 40), bar_rect)
        fill_width = int(bar_width * max(0, elite.health) / elite.max_health)
        if fill_width > 0:
            pygame.draw.rect(
                self.screen,
                profile.color,
                (bar_rect.x, bar_rect.y, fill_width, bar_height),
            )
        pygame.draw.rect(self.screen, WHITE, bar_rect, 1)
