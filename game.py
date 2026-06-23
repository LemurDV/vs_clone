import json
from pathlib import Path

import pygame

from elements.element_manager import ElementManager
from entities.player import Player
from settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, SPAWN_RATE, WHITE
from systems.collision_system import CollisionSystem
from systems.enemy_manager import EnemyManager
from systems.evolution_manager import WeaponEvolutionManager
from systems.loot_system import LootSystem
from systems.particle_system import ParticleSystem
from ui.base_hud import BaseHud
from ui.element_menu import ElementMenu
from ui.upgrade_menu import UpgradeMenu
from upgrades.upgrade_manager import UpgradeManager
from weapons import (
    AuraWeapon,
    LaserBeamWeapon,
    LightningBallWeapon,
    MagicBulletWeapon,
    ScytheWeapon,
)


class Game:
    """Main game controller."""

    SAVE_PATH = Path("save_data.json")

    def __init__(self):
        self.resolutions = [
            (800, 600),
            (1024, 768),
            (1280, 720),
            (1366, 768),
            (1600, 900),
            (1920, 1080),
        ]
        self.selected_resolution_index = 0
        self.screen_width, self.screen_height = self.resolutions[0]
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        self.clock = pygame.time.Clock()
        self.running = True
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 20)
        self.title_font = pygame.font.Font(None, 58)
        self.large_font = pygame.font.Font(None, 44)

        self.profile_gold = 0
        self.unlocked_characters = {0, 1, 2}
        self.state = "main_menu"
        self.menu_buttons = []
        self.setup_buttons = []
        self.settings_buttons = []

        self.characters = self._build_characters()
        self.maps = self._build_maps()
        self.difficulties = self._build_difficulties()
        self.selected_character = 0
        self.selected_map = 0
        self.selected_difficulty = 1
        self.show_hints = True

        self.background_source = pygame.image.load("assets/maps/map_1.png").convert()
        self.world_background = None
        self.world_width = self.screen_width
        self.world_height = self.screen_height
        self.camera_x = 0
        self.camera_y = 0

        self.player = None
        self.enemy_manager = None
        self.collision_system = None
        self.upgrade_manager = None
        self.upgrade_menu = None
        self.element_manager = None
        self.element_menu = None
        self.particle_system = None
        self.loot_manager = None
        self.hud = None
        self.load_profile()
        self.apply_resolution()
        self.reset_runtime_flags()

    def _build_characters(self):
        sprite = "assets/characters/wizard.jpg"
        return [
            self._character("Арканист", "баланс", MagicBulletWeapon, 95, 2.15, 5, 0.07, 115, 0),
            self._character("Жнец", "ближний бой", ScytheWeapon, 120, 1.9, 7, 0.04, 90, 0, vampire=2),
            self._character("Хранитель", "выживание", AuraWeapon, 145, 1.75, 4, 0.03, 100, 0, hp_regen=4),
            self._character("Громовержец", "цепной урон", LightningBallWeapon, 100, 2.05, 6, 0.08, 105, 40),
            self._character("Лучник", "лазер", LaserBeamWeapon, 90, 2.25, 6, 0.1, 95, 75),
            self._character("Алхимик", "быстрый рост", MagicBulletWeapon, 85, 2.0, 4, 0.06, 130, 120, exp_boost=2),
            self._character("Берсерк", "урон", ScytheWeapon, 115, 2.1, 9, 0.12, 80, 180),
            self._character("Монах", "регенерация", AuraWeapon, 135, 1.95, 5, 0.05, 110, 250, hp_regen=6),
            self._character("Искра", "скорость", LightningBallWeapon, 80, 2.55, 5, 0.14, 115, 340),
            self._character("Владыка", "поздняя игра", LaserBeamWeapon, 150, 2.0, 10, 0.1, 140, 500, vampire=3),
        ]

    def _character(
        self,
        name,
        role,
        weapon,
        health,
        speed,
        base_damage,
        critical_chance,
        magnet_radius,
        cost,
        **extra,
    ):
        data = {
            "name": name,
            "role": role,
            "weapon": weapon,
            "sprite": "assets/characters/wizard.jpg",
            "health": health,
            "speed": speed,
            "base_damage": base_damage,
            "critical_chance": critical_chance,
            "magnet_radius": magnet_radius,
            "cost": cost,
        }
        data.update(extra)
        return data

    def _build_maps(self):
        return [
            {
                "name": "Лесная равнина",
                "size": (1800, 1400),
                "tint": (34, 80, 48),
                "description": "просторная стартовая карта",
            },
            {
                "name": "Пепельное поле",
                "size": (2200, 1600),
                "tint": (88, 54, 42),
                "description": "больше места и длиннее забег",
            },
            {
                "name": "Сумрачный круг",
                "size": (1600, 1600),
                "tint": (46, 50, 84),
                "description": "компактная арена с плотным давлением",
            },
        ]

    def _build_difficulties(self):
        return [
            self._difficulty("Легко", "мягкий старт", 0.85, 0.8, 0.9, 0.75, 1.1, 0.8),
            self._difficulty("Нормально", "базовый баланс", 1.0, 1.0, 1.0, 1.0, 1.0, 1.0),
            self._difficulty("Тяжело", "быстрее и опаснее", 1.25, 1.25, 1.12, 1.25, 1.2, 1.25),
        ]

    def _difficulty(
        self, name, description, health, damage, speed, spawn, experience, multiplier
    ):
        return {
            "name": name,
            "description": description,
            "health": health,
            "damage": damage,
            "speed": speed,
            "spawn": spawn,
            "experience": experience,
            "multiplier": multiplier,
        }

    def reset_runtime_flags(self):
        self.start_time = pygame.time.get_ticks()
        self.last_spawn_time = 0
        self.game_time = 0
        self.pause_started_at = 0
        self.total_pause_time = 0
        self.enemies_killed = 0
        self.coins_collected = 0
        self.game_paused = False
        self.manual_paused = False
        self.game_over = False
        self.run_gold_awarded = False
        self.notification_text = ""
        self.notification_until = 0
        self.experience_orbs = []
        self.loot_items = []
        self.run_duration = 600000
        self.run_completed = False

    def get_selected_run_duration(self):
        durations = [600000, 720000, 480000]
        if 0 <= self.selected_map < len(durations):
            return durations[self.selected_map]
        return durations[0]

    def get_run_remaining_time(self):
        return max(0, self.run_duration - self.game_time)

    def get_run_progress(self):
        if self.run_duration <= 0:
            return 0
        return max(0, min(1, self.game_time / self.run_duration))

    def load_profile(self):
        if not self.SAVE_PATH.exists():
            return

        try:
            with self.SAVE_PATH.open("r", encoding="utf-8") as save_file:
                data = json.load(save_file)
        except (OSError, json.JSONDecodeError):
            return

        self.profile_gold = int(data.get("profile_gold", self.profile_gold))
        unlocked = data.get("unlocked_characters", list(self.unlocked_characters))
        self.unlocked_characters = {int(index) for index in unlocked}
        self.unlocked_characters.update({0, 1, 2})
        self.show_hints = bool(data.get("show_hints", self.show_hints))
        resolution_index = int(
            data.get("selected_resolution_index", self.selected_resolution_index)
        )
        self.selected_resolution_index = max(
            0, min(len(self.resolutions) - 1, resolution_index)
        )

    def save_profile(self):
        data = {
            "profile_gold": self.profile_gold,
            "unlocked_characters": sorted(self.unlocked_characters),
            "selected_resolution_index": self.selected_resolution_index,
            "show_hints": self.show_hints,
        }
        with self.SAVE_PATH.open("w", encoding="utf-8") as save_file:
            json.dump(data, save_file, ensure_ascii=False, indent=2)

    def current_resolution_label(self):
        width, height = self.resolutions[self.selected_resolution_index]
        return f"{width} x {height}"

    def apply_resolution(self):
        self.screen_width, self.screen_height = self.resolutions[
            self.selected_resolution_index
        ]
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        if self.hud:
            self.hud.screen = self.screen
        self.update_camera()

    def next_resolution(self):
        self.selected_resolution_index = (
            self.selected_resolution_index + 1
        ) % len(self.resolutions)
        self.apply_resolution()
        self.save_profile()

    def previous_resolution(self):
        self.selected_resolution_index = (
            self.selected_resolution_index - 1
        ) % len(self.resolutions)
        self.apply_resolution()
        self.save_profile()

    def start_run(self):
        character = self.characters[self.selected_character]
        game_map = self.maps[self.selected_map]
        difficulty = self.difficulties[self.selected_difficulty]
        self.reset_runtime_flags()
        self.run_duration = self.get_selected_run_duration()
        map_width, map_height = game_map["size"]
        self.world_width = max(map_width, self.screen_width)
        self.world_height = max(map_height, self.screen_height)
        self.world_background = self._create_world_background(game_map)

        self.player = Player(
            x=self.world_width // 2,
            y=self.world_height // 2,
            evolution_manager=WeaponEvolutionManager(),
            preset=character,
        )
        self.player.bounds_width = self.world_width
        self.player.bounds_height = self.world_height
        self.player.add_weapon(character["weapon"]())

        self.enemy_manager = EnemyManager(difficulty)
        self.collision_system = CollisionSystem(self)
        self.upgrade_manager = UpgradeManager()
        self.upgrade_menu = UpgradeMenu(self)
        self.element_manager = ElementManager()
        self.element_menu = ElementMenu(self)
        self.particle_system = ParticleSystem()
        self.loot_manager = LootSystem()
        self.hud = BaseHud(self)
        self.update_camera()
        self.state = "playing"
        self.show_notification(f"{character['name']} выходит на карту")

    def _create_world_background(self, game_map):
        tile = pygame.transform.scale(
            self.background_source, (self.screen_width, self.screen_height)
        )
        world_size = (
            max(game_map["size"][0], self.screen_width),
            max(game_map["size"][1], self.screen_height),
        )
        surface = pygame.Surface(world_size)
        for x in range(0, world_size[0], self.screen_width):
            for y in range(0, world_size[1], self.screen_height):
                surface.blit(tile, (x, y))

        tint = pygame.Surface(world_size, pygame.SRCALPHA)
        tint.fill((*game_map["tint"], 70))
        surface.blit(tint, (0, 0))
        return surface

    def request_upgrade_menu(self):
        self.manual_paused = False
        self.game_paused = True
        random_upgrades = self.upgrade_manager.get_random_upgrades(count=3)
        self.upgrade_menu.show(random_upgrades)
        self.show_notification("Новый уровень! Выберите улучшение")

    def request_element_menu(self):
        if self.game_paused or self.manual_paused or self.game_over:
            return

        self.game_paused = True
        random_elements = self.element_manager.get_random_elements(count=3)
        self.element_menu.show(random_elements)
        self.show_notification("Выберите элемент")

    def on_upgrade_selected(self):
        self.player.complete_level_up()
        self.game_paused = False

    def add_loot_item(self, item):
        self.loot_items.append(item)

    def enemy_died(self, enemy):
        self.loot_manager.drop_from_enemy(enemy, self)
        self.enemies_killed += 1

    def toggle_pause(self):
        if self.state != "playing" or self.game_paused or self.game_over:
            return

        self.manual_paused = not self.manual_paused
        if self.manual_paused:
            self.pause_started_at = pygame.time.get_ticks()
            self.show_notification("Пауза")
            return

        pause_duration = pygame.time.get_ticks() - self.pause_started_at
        self.total_pause_time += pause_duration
        self.enemy_manager.start_time += pause_duration
        self.show_notification("Продолжаем")

    def show_notification(self, text, duration=1800):
        self.notification_text = text
        self.notification_until = pygame.time.get_ticks() + duration

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif self.state == "main_menu":
                self.handle_main_menu_event(event)
            elif self.state == "settings":
                self.handle_settings_event(event)
            elif self.state == "setup":
                self.handle_setup_event(event)
            elif self.state == "playing":
                self.handle_playing_event(event)

    def handle_main_menu_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.running = False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for label, rect in self.menu_buttons:
                if rect.collidepoint(event.pos):
                    if label == "play":
                        self.state = "setup"
                    elif label == "settings":
                        self.state = "settings"
                    elif label == "exit":
                        self.running = False

    def handle_settings_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = "main_menu"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for label, rect in self.settings_buttons:
                if rect.collidepoint(event.pos):
                    if label == "hints":
                        self.show_hints = not self.show_hints
                        self.save_profile()
                    elif label == "resolution_prev":
                        self.previous_resolution()
                    elif label == "resolution_next":
                        self.next_resolution()
                    elif label == "back":
                        self.state = "main_menu"

    def handle_setup_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = "main_menu"
            elif event.key == pygame.K_RETURN:
                self.try_start_selected_run()

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return

        for label, value, rect in self.setup_buttons:
            if not rect.collidepoint(event.pos):
                continue
            if label == "character":
                self.select_or_buy_character(value)
            elif label == "map":
                self.selected_map = value
            elif label == "difficulty":
                self.selected_difficulty = value
            elif label == "start":
                self.try_start_selected_run()
            elif label == "back":
                self.state = "main_menu"

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = "main_menu"
            elif event.key == pygame.K_p:
                self.toggle_pause()
            elif self.game_over and event.key == pygame.K_r:
                self.state = "setup"
                return

            if self.game_paused and self.upgrade_menu.active:
                self.upgrade_menu.handle_keydown(event.key)

            if self.game_paused and self.element_menu.active:
                self.element_menu.handle_keydown(event.key)

        elif self.game_paused and self.upgrade_menu.active:
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.upgrade_menu.handle_mouse_click(event.pos, event.button)
            elif event.type == pygame.MOUSEMOTION:
                self.upgrade_menu.handle_mouse_motion(event.pos)
        elif self.game_paused and self.element_menu.active:
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.element_menu.handle_mouse_click(event.pos, event.button)
            elif event.type == pygame.MOUSEMOTION:
                self.element_menu.handle_mouse_motion(event.pos)

    def select_or_buy_character(self, index):
        character = self.characters[index]
        if index in self.unlocked_characters:
            self.selected_character = index
            return

        cost = character["cost"]
        if self.profile_gold >= cost:
            self.profile_gold -= cost
            self.unlocked_characters.add(index)
            self.selected_character = index
            self.save_profile()
            self.show_notification(f"Открыт персонаж: {character['name']}")
        else:
            self.show_notification(f"Нужно золота: {cost}")

    def try_start_selected_run(self):
        if self.selected_character not in self.unlocked_characters:
            self.show_notification("Персонаж еще закрыт")
            return
        self.start_run()

    def update(self):
        if self.state != "playing":
            return

        self.game_time = (
            pygame.time.get_ticks() - self.start_time - self.total_pause_time
        )

        if self.game_paused or self.manual_paused or self.game_over:
            return

        if self.game_time >= self.run_duration:
            self.finish_run(completed=True)
            return

        if self.player.active:
            self.player.update(self)
            self.collision_system.update()
        else:
            self.finish_run(completed=False)
            return

        for enemy in self.enemy_manager.enemies[:]:
            if enemy.active:
                enemy.update(self)
            else:
                self.enemy_manager.enemies.remove(enemy)

        for orb in self.experience_orbs[:]:
            if orb.active:
                orb.update(self)
            else:
                self.experience_orbs.remove(orb)

        for loot in self.loot_items[:]:
            loot.update(self)
            if not loot.active:
                self.loot_items.remove(loot)

        self.particle_system.update()
        self.update_camera()

        current_time = pygame.time.get_ticks()
        if current_time - self.last_spawn_time > SPAWN_RATE:
            self.enemy_manager.spawn_enemy(
                current_level=self.player.level,
                game=self,
            )
            self.last_spawn_time = current_time

    def finish_run(self, completed=False):
        self.game_over = True
        self.run_completed = completed
        if not self.run_gold_awarded:
            completion_bonus = 50 if completed else 0
            reward = self.player.coins + self.enemies_killed // 10 + completion_bonus
            self.profile_gold += reward
            self.run_gold_awarded = True
            self.save_profile()
            self.show_notification(f"Получено золота: {reward}", duration=3000)

    def update_camera(self):
        if not self.player:
            return
        target_x = self.player.rect.centerx - self.screen_width // 2
        target_y = self.player.rect.centery - self.screen_height // 2
        self.camera_x = max(
            0, min(self.world_width - self.screen_width, target_x)
        )
        self.camera_y = max(
            0, min(self.world_height - self.screen_height, target_y)
        )

    def draw(self):
        if self.state == "main_menu":
            self.draw_main_menu()
        elif self.state == "settings":
            self.draw_settings()
        elif self.state == "setup":
            self.draw_setup()
        elif self.state == "playing":
            self.draw_game()
        pygame.display.flip()

    def draw_main_menu(self):
        self.draw_menu_background()
        title = self.title_font.render("VAMPIRE SURVIVORS CLONE", True, WHITE)
        subtitle = self.font.render(
            f"Золото профиля: {self.profile_gold}", True, (255, 220, 100)
        )
        self.screen.blit(
            title, (self.screen_width // 2 - title.get_width() // 2, 92)
        )
        self.screen.blit(
            subtitle, (self.screen_width // 2 - subtitle.get_width() // 2, 150)
        )

        button_x = self.screen_width // 2 - 100
        self.menu_buttons = [
            ("play", self.draw_button("Играть", button_x, 230, 200, 46)),
            ("settings", self.draw_button("Настройки", button_x, 292, 200, 46)),
            ("exit", self.draw_button("Выход", button_x, 354, 200, 46)),
        ]

    def draw_settings(self):
        self.draw_menu_background()
        title = self.title_font.render("НАСТРОЙКИ", True, WHITE)
        self.screen.blit(
            title, (self.screen_width // 2 - title.get_width() // 2, 92)
        )

        button_x = self.screen_width // 2 - 150
        hint_label = "Подсказки: вкл" if self.show_hints else "Подсказки: выкл"
        self.settings_buttons = [
            ("resolution_prev", self.draw_button("<", button_x, 200, 42, 46)),
            (
                "resolution_next",
                self.draw_button(
                    f"Разрешение: {self.current_resolution_label()}",
                    button_x + 52,
                    200,
                    248,
                    46,
                ),
            ),
            ("hints", self.draw_button(hint_label, button_x, 266, 300, 46)),
            ("back", self.draw_button("Назад", button_x + 50, 336, 200, 46)),
        ]

    def draw_setup(self):
        self.draw_menu_background()
        self.setup_buttons = []

        title = self.large_font.render("НАСТРОЙКА ЗАБЕГА", True, WHITE)
        gold = self.font.render(f"Золото: {self.profile_gold}", True, (255, 220, 100))
        self.screen.blit(title, (24, 18))
        self.screen.blit(gold, (self.screen_width - gold.get_width() - 32, 24))

        self.draw_character_grid()
        self.draw_map_selector()
        self.draw_difficulty_selector()

        self.setup_buttons.append(
            (
                "start",
                None,
                self.draw_button(
                    "Начать",
                    self.screen_width - 252,
                    self.screen_height - 68,
                    110,
                    42,
                ),
            )
        )
        self.setup_buttons.append(
            (
                "back",
                None,
                self.draw_button(
                    "Назад",
                    self.screen_width - 128,
                    self.screen_height - 68,
                    92,
                    42,
                ),
            )
        )

    def draw_character_grid(self):
        label = self.font.render("Персонажи", True, WHITE)
        self.screen.blit(label, (28, 72))
        side_panel_x = max(548, self.screen_width - 256)
        available_width = side_panel_x - 56
        columns = 5 if self.screen_width < 1100 else 6
        card_gap = 10
        card_width = (available_width - card_gap * (columns - 1)) // columns
        card_width = max(92, min(128, card_width))
        card_height = 100

        for index, character in enumerate(self.characters):
            col = index % columns
            row = index // columns
            rect = pygame.Rect(
                28 + col * (card_width + card_gap),
                102 + row * 112,
                card_width,
                card_height,
            )
            unlocked = index in self.unlocked_characters
            selected = index == self.selected_character
            fill = (30, 42, 50) if unlocked else (28, 28, 32)
            border = (255, 230, 120) if selected else (120, 130, 140)
            pygame.draw.rect(self.screen, fill, rect)
            pygame.draw.rect(self.screen, border, rect, 3 if selected else 1)

            self.draw_text_fit(
                character["name"],
                self.small_font,
                WHITE,
                rect.x + 6,
                rect.y + 8,
                rect.width - 12,
            )
            self.draw_wrapped_text(
                character["role"],
                self.small_font,
                (185, 205, 210),
                pygame.Rect(rect.x + 6, rect.y + 28, rect.width - 12, 34),
                max_lines=2,
            )

            if unlocked:
                stats_text = f"HP {character['health']} DMG {character['base_damage']}"
                stats_color = (170, 230, 170)
            else:
                stats_text = f"Купить: {character['cost']}"
                stats_color = (255, 190, 90)
            self.draw_text_fit(
                stats_text,
                self.small_font,
                stats_color,
                rect.x + 6,
                rect.y + 68,
                rect.width - 12,
            )
            self.setup_buttons.append(("character", index, rect))

    def draw_map_selector(self):
        label = self.font.render("Карта", True, WHITE)
        self.screen.blit(label, (28, 334))
        side_panel_x = max(548, self.screen_width - 256)
        available_width = min(520, side_panel_x - 56)
        card_width = (available_width - 24) // 3

        for index, game_map in enumerate(self.maps):
            rect = pygame.Rect(28 + index * (card_width + 12), 364, card_width, 88)
            selected = index == self.selected_map
            pygame.draw.rect(self.screen, (*game_map["tint"], 255), rect)
            pygame.draw.rect(
                self.screen,
                (255, 230, 120) if selected else WHITE,
                rect,
                3 if selected else 1,
            )
            self.draw_text_fit(
                game_map["name"],
                self.small_font,
                WHITE,
                rect.x + 8,
                rect.y + 8,
                rect.width - 16,
            )
            self.draw_wrapped_text(
                game_map["description"],
                self.small_font,
                WHITE,
                pygame.Rect(rect.x + 8, rect.y + 30, rect.width - 16, 32),
                max_lines=2,
            )
            size = f"{game_map['size'][0]}x{game_map['size'][1]}"
            self.draw_text_fit(
                size,
                self.small_font,
                WHITE,
                rect.x + 8,
                rect.y + 68,
                rect.width - 16,
            )
            self.setup_buttons.append(("map", index, rect))

    def draw_difficulty_selector(self):
        side_x = max(548, self.screen_width - 256)
        label = self.font.render("Сложность", True, WHITE)
        self.screen.blit(label, (side_x, 72))

        for index, difficulty in enumerate(self.difficulties):
            rect = pygame.Rect(side_x, 102 + index * 88, 216, 70)
            selected = index == self.selected_difficulty
            pygame.draw.rect(self.screen, (28, 34, 42), rect)
            pygame.draw.rect(
                self.screen,
                (255, 230, 120) if selected else WHITE,
                rect,
                3 if selected else 1,
            )
            self.draw_text_fit(
                difficulty["name"],
                self.font,
                WHITE,
                rect.x + 10,
                rect.y + 8,
                rect.width - 20,
            )
            self.draw_text_fit(
                difficulty["description"],
                self.small_font,
                WHITE,
                rect.x + 10,
                rect.y + 32,
                rect.width - 20,
            )
            mods = f"враги x{difficulty['health']:.2f} | спавн x{difficulty['spawn']:.2f}"
            self.draw_text_fit(
                mods,
                self.small_font,
                (180, 220, 180),
                rect.x + 10,
                rect.y + 50,
                rect.width - 20,
            )
            self.setup_buttons.append(("difficulty", index, rect))

    def draw_game(self):
        if self.world_background:
            area = pygame.Rect(
                int(self.camera_x),
                int(self.camera_y),
                self.screen_width,
                self.screen_height,
            )
            self.screen.blit(self.world_background, (0, 0), area)
        else:
            self.screen.fill((20, 28, 34))

        self.shift_world_for_draw(-self.camera_x, -self.camera_y)
        try:
            for orb in self.experience_orbs:
                orb.draw(self.screen)
            for loot in self.loot_items:
                loot.draw(self.screen)
            for enemy in self.enemy_manager.enemies:
                enemy.draw(self.screen)
            if self.player.active:
                self.player.draw(self.screen)
            self.particle_system.draw(self.screen)
        finally:
            self.shift_world_for_draw(self.camera_x, self.camera_y)

        self.hud.draw_ui()
        self.upgrade_menu.draw(self.screen)
        self.element_menu.draw(self.screen)
        self.draw_notification()
        self.draw_pause_overlay()
        self.draw_game_over()

    def shift_world_for_draw(self, dx, dy):
        for obj in [
            self.player,
            *self.enemy_manager.enemies,
            *self.loot_items,
            *self.experience_orbs,
        ]:
            if obj and hasattr(obj, "rect"):
                obj.rect.move_ip(int(dx), int(dy))

        for weapon in self.player.weapons.values():
            for projectile in getattr(weapon, "projectiles", []):
                projectile.x += dx
                projectile.y += dy
                projectile.rect.move_ip(int(dx), int(dy))
            for effect in getattr(weapon, "lightning_effects", []):
                effect["start_pos"] = (
                    effect["start_pos"][0] + dx,
                    effect["start_pos"][1] + dy,
                )
                effect["end_pos"] = (
                    effect["end_pos"][0] + dx,
                    effect["end_pos"][1] + dy,
                )
            for beam in getattr(weapon, "active_beams", []):
                beam["start"] = (beam["start"][0] + dx, beam["start"][1] + dy)
                beam["end"] = (beam["end"][0] + dx, beam["end"][1] + dy)

        for text in [
            *self.particle_system.damage_texts,
            *self.particle_system.heal_texts,
        ]:
            text.x += dx
            text.y += dy

    def draw_menu_background(self):
        self.screen.fill((17, 22, 30))
        if self.background_source:
            preview = pygame.transform.scale(
                self.background_source, (self.screen_width, self.screen_height)
            )
            self.screen.blit(preview, (0, 0))
        overlay = pygame.Surface(
            (self.screen_width, self.screen_height), pygame.SRCALPHA
        )
        overlay.fill((0, 0, 0, 165))
        self.screen.blit(overlay, (0, 0))

    def draw_button(self, text, x, y, width, height):
        rect = pygame.Rect(x, y, width, height)
        mouse_over = rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen, (42, 52, 64), rect)
        pygame.draw.rect(
            self.screen,
            (255, 230, 120) if mouse_over else WHITE,
            rect,
            2,
        )
        self.draw_text_fit(
            text,
            self.font,
            WHITE,
            rect.x + 10,
            rect.y + height // 2 - self.font.get_height() // 2,
            rect.width - 20,
            center=True,
        )
        return rect

    def draw_text_fit(self, text, font, color, x, y, max_width, center=False):
        text = str(text)
        if font.size(text)[0] <= max_width:
            surface = font.render(text, True, color)
        else:
            ellipsis = "..."
            clipped = text
            while clipped and font.size(clipped + ellipsis)[0] > max_width:
                clipped = clipped[:-1]
            surface = font.render(clipped + ellipsis, True, color)

        draw_x = x + (max_width - surface.get_width()) // 2 if center else x
        self.screen.blit(surface, (draw_x, y))

    def draw_wrapped_text(self, text, font, color, rect, max_lines=2):
        words = str(text).split()
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if font.size(candidate)[0] <= rect.width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        lines = lines[:max_lines]
        if len(lines) == max_lines and font.size(lines[-1])[0] > rect.width:
            while lines[-1] and font.size(lines[-1] + "...")[0] > rect.width:
                lines[-1] = lines[-1][:-1]
            lines[-1] += "..."

        for index, line in enumerate(lines):
            self.draw_text_fit(
                line,
                font,
                color,
                rect.x,
                rect.y + index * font.get_height(),
                rect.width,
            )

    def draw_notification(self):
        if not self.notification_text:
            return
        if pygame.time.get_ticks() > self.notification_until:
            self.notification_text = ""
            return

        text = self.font.render(self.notification_text, True, (255, 230, 120))
        padding = 14
        rect = pygame.Rect(
            self.screen_width // 2 - text.get_width() // 2 - padding,
            52,
            text.get_width() + padding * 2,
            text.get_height() + padding,
        )
        surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        surface.fill((0, 0, 0, 170))
        self.screen.blit(surface, rect.topleft)
        self.screen.blit(text, (rect.x + padding, rect.y + padding // 2))

    def draw_pause_overlay(self):
        if not self.manual_paused:
            return

        overlay = pygame.Surface(
            (self.screen_width, self.screen_height), pygame.SRCALPHA
        )
        overlay.fill((0, 0, 0, 175))
        self.screen.blit(overlay, (0, 0))

        title = self.large_font.render("ПАУЗА", True, (255, 230, 120))
        hint = self.font.render("P - продолжить | ESC - в меню", True, WHITE)
        self.screen.blit(
            title, (self.screen_width // 2 - title.get_width() // 2, 220)
        )
        self.screen.blit(
            hint, (self.screen_width // 2 - hint.get_width() // 2, 285)
        )

    def draw_game_over(self):
        if not self.game_over:
            return

        overlay = pygame.Surface(
            (self.screen_width, self.screen_height), pygame.SRCALPHA
        )
        overlay.fill((0, 0, 0, 210))
        self.screen.blit(overlay, (0, 0))

        minutes = self.game_time // 60000
        seconds = (self.game_time % 60000) // 1000
        completion_bonus = 50 if self.run_completed else 0
        reward = self.player.coins + self.enemies_killed // 10 + completion_bonus
        title = self.large_font.render("ИГРА ОКОНЧЕНА", True, (255, 90, 90))
        stats = self.font.render(
            f"Время: {minutes:02d}:{seconds:02d} | Убито: {self.enemies_killed} | Золото: +{reward}",
            True,
            WHITE,
        )
        hint = self.font.render(
            "R - к настройке забега | ESC - в меню", True, (255, 230, 120)
        )

        self.screen.blit(
            title, (self.screen_width // 2 - title.get_width() // 2, 205)
        )
        self.screen.blit(
            stats, (self.screen_width // 2 - stats.get_width() // 2, 275)
        )
        self.screen.blit(
            hint, (self.screen_width // 2 - hint.get_width() // 2, 320)
        )
