from dataclasses import replace
import random

import pygame

from elements.blood_element import BloodElement
from elements.element_manager import ElementManager
from elements.fire_element import FireElement
from elements.toxic_element import ToxicElement
from elements.water_element import WaterElement
from elements.wind_element import WindElement
from entities.loot.power_orb import PowerOrb
from entities.loot_notification import LootNotification
from entities.player import Player
from meta.characters import CHARACTERS, Character
from meta.items import (
    apply_item_affixes,
    apply_legendary_powers,
    roll_item,
)
from meta.weapons import get_starter_weapon
from settings import (
    DEBUG_LEGENDARY_SPAWN,
    DEBUG_POWER_ORB,
    DEBUG_RUN_EVENTS,
    ELITE_DEATH_BURST_COUNT,
    ELITE_DEATH_BURST_SIZE,
    FPS,
    GEM_BLOOD,
    GEM_FIRE,
    GEM_TOXIC,
    GEM_WATER,
    GEM_WIND,
    HITSTOP_ELITE_DEATH_MS,
    JUICE_ENABLED,
    KILL_STREAK_FIRST,
    KILL_STREAK_STEP,
    KILL_STREAK_WINDOW_MS,
    LEGENDARY_POWER_IDS,
    LEGENDARY_POWERS,
    POWER_ORB_IDS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHAKE_ELITE_DEATH_DURATION_MS,
    SHAKE_ELITE_DEATH_INTENSITY,
    YELLOW,
)
from systems.camera import Camera
from systems.collision_system import CollisionSystem
from systems.enemy_manager import EnemyManager
from systems.loot_system import LootSystem
from systems.particle_system import ParticleSystem
from systems.run_events import RunEventManager
from ui.base_hud import BaseHud
from ui.element_menu import ElementMenu
from ui.upgrade_menu import UpgradeMenu
from upgrades.upgrade_manager import UpgradeManager


# Камень -> элемент забега: самоцвет в сокете оружия даёт свой элемент
GEM_ELEMENTS = {
    GEM_FIRE: FireElement,
    GEM_TOXIC: ToxicElement,
    GEM_BLOOD: BloodElement,
    GEM_WATER: WaterElement,
    GEM_WIND: WindElement,
}


class Game:
    """Основной класс игры"""

    def __init__(
        self,
        character: Character | None = None,
        weapon_class: type | None = None,
        difficulty_tier: int = 1,
        meta_save=None,
    ):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.background = pygame.image.load("assets/maps/map_1.png")
        self.background = pygame.transform.scale(
            self.background, (SCREEN_WIDTH, SCREEN_HEIGHT)
        )
        self.clock = pygame.time.Clock()
        self.running = True
        self.quit_app = False
        self.player_died = False
        self.font = pygame.font.Font(None, 24)
        self.character = character if character else CHARACTERS[0]
        self.weapon_class = (
            weapon_class
            if weapon_class
            else get_starter_weapon(self.character.starter_weapon_id).weapon_class
        )
        self.meta_save = meta_save

        # Игровые объекты
        self.player = Player(
            x=SCREEN_WIDTH // 2,
            y=SCREEN_HEIGHT // 2,
            sprite_path=self.character.sprite_path,
        )
        # Ссылка на игру для хуков легендарных свойств: доступна сразу,
        # не только с первого update()
        self.player.game = self
        self.experience_orbs = []
        self.enemy_projectiles = []

        # Лут и предметы
        self.loot_items = []  # TODO: добавить лут систему или манагера?
        # Лут-фид в HUD: иконки и названия поднятого лута
        self.loot_notifications = []

        # Время
        self.start_time = pygame.time.get_ticks()
        self.last_spawn_time = 0
        self.game_time = 0
        self.last_key_press_time = 0

        # Статистика
        self.enemies_killed = 0
        self.coins_collected = 0

        # Джус: хитстоп (микро-заморозка) и киллстрик
        self.hitstop_until = 0
        self.kill_streak_count = 0
        self.last_kill_time = 0

        # Флаг для паузы при выборе улучшений
        self.game_paused = False

        # Системы
        self.camera = Camera()
        self.camera.follow(self.player.rect)
        self.enemy_manager = EnemyManager(start_tier=difficulty_tier)
        self.collision_system = CollisionSystem(self)
        # upgrades
        self.upgrade_manager = UpgradeManager()
        self.upgrade_menu = UpgradeMenu(
            self, on_select=self.on_upgrade_selected
        )
        # elements
        self.element_manager = ElementManager()
        self.element_menu = ElementMenu(
            self, on_select=self.on_upgrade_selected
        )

        self.particle_system = ParticleSystem()
        self.loot_manager = LootSystem()
        self.hud = BaseHud(self)
        # Динамика рана: волны и случайные события
        self.run_events = RunEventManager()

        # Инициализация
        self.init_game()

    def init_game(self):
        """Инициализация игры: выбранное стартовое оружие + экипировка героя"""
        self.player.add_weapon(self.weapon_class())
        self.apply_character_bonuses()
        if self.meta_save:
            apply_item_affixes(self.meta_save, self)
            apply_legendary_powers(self.meta_save, self)
            self.apply_socketed_element()

    def apply_character_bonuses(self):
        """Врождённые особенности героя: действуют весь забег.

        Применяются до экипировки и мета-прокачки, бонусы складываются.
        Ключи innate_bonuses - атрибуты Player, значения - прибавка.
        """
        for attribute, value in self.character.innate_bonuses.items():
            current = getattr(self.player, attribute)
            setattr(self.player, attribute, current + value)

    def apply_socketed_element(self):
        """Самоцвет, вставленный в оружие героя, действует весь забег"""
        socketed = self.meta_save.socketed_gem(self.character.id)
        if not socketed:
            return

        gem_id, level = socketed
        element_class = GEM_ELEMENTS.get(gem_id)
        if element_class:
            self.player.add_element(element_class(level=level))

    def spawn_debug_legendary(self):
        """Отладка: положить по легендарке каждого эффекта в инвентарь (G)"""
        if not DEBUG_LEGENDARY_SPAWN:
            return
        for power_id in sorted(LEGENDARY_POWER_IDS):
            power = LEGENDARY_POWERS[power_id]
            item = replace(
                roll_item(power.slot_id, "orange"),
                legendary_power=power_id,
            )
            if self.meta_save:
                self.meta_save.inventory.append(item)
        if self.meta_save:
            self.meta_save.save()

    def spawn_debug_power_orbs(self):
        """Отладка: положить по сфере каждого типа под ноги герою (O)"""
        if not DEBUG_POWER_ORB:
            return
        for index, orb_id in enumerate(sorted(POWER_ORB_IDS)):
            self.add_loot_item(
                PowerOrb(
                    self.player.rect.centerx + index * 30 - 60,
                    self.player.rect.centery + 50,
                    orb_id,
                )
            )

    def debug_force_run_events(self):
        """Отладка (T): форсировать волну и случайное событие сейчас"""
        if not DEBUG_RUN_EVENTS:
            return
        now = pygame.time.get_ticks()
        self.run_events.trigger_wave(self, now)
        self.run_events.trigger_event(self, now)

    def request_upgrade_menu(self):
        self.game_paused = True
        random_upgrades = self.upgrade_manager.get_random_upgrades(
            count=3, player=self.player
        )
        self.upgrade_menu.show(random_upgrades)

    def request_element_menu(self):
        self.game_paused = True
        random_elements = self.element_manager.get_random_elements(count=3)
        self.element_menu.show(random_elements)

    def on_upgrade_selected(self):
        self.player.complete_level_up()
        self.game_paused = False

    def add_loot_item(self, item):
        self.loot_items.append(item)

    def add_loot_notification(self, icon, text, color):
        """Записать поднятый лут в фид HUD (иконка + название)"""
        if icon.get_size() != (20, 20):
            icon = pygame.transform.scale(icon, (20, 20))
        self.loot_notifications.append(LootNotification(icon, text, color))

    def enemy_died(self, enemy, source="direct"):
        self.loot_manager.drop_from_enemy(enemy, self)
        self.enemies_killed += 1
        # Событие убийства для легендарных свойств (Снежный ком, Трупный
        # взрыв и др.): source - чем добит враг
        self.player.on_enemy_killed(enemy, source)
        self.play_death_effects(enemy)

    def play_death_effects(self, enemy):
        """Джус смерти: брызги, у элиты - тряска и хитстоп, серии убийств"""
        x, y = enemy.rect.center
        if enemy.is_elite:
            self.particle_system.spawn_burst(
                x,
                y,
                enemy.color,
                count=ELITE_DEATH_BURST_COUNT,
                size=ELITE_DEATH_BURST_SIZE,
            )
            self.camera.shake(
                SHAKE_ELITE_DEATH_INTENSITY, SHAKE_ELITE_DEATH_DURATION_MS
            )
            self.request_hitstop(HITSTOP_ELITE_DEATH_MS)
        else:
            self.particle_system.spawn_burst(x, y, enemy.color)
        self.track_kill_streak(x, y)

    def request_hitstop(self, duration_ms):
        """Микро-заморозка игры: логика встаёт, картинка живёт"""
        if not JUICE_ENABLED:
            return
        now = pygame.time.get_ticks()
        self.hitstop_until = max(self.hitstop_until, now + duration_ms)

    def track_kill_streak(self, x, y):
        """Серия убийств: плашка у героя на круглых числах серии"""
        now = pygame.time.get_ticks()
        if now - self.last_kill_time <= KILL_STREAK_WINDOW_MS:
            self.kill_streak_count += 1
        else:
            self.kill_streak_count = 1
        self.last_kill_time = now

        streak = self.kill_streak_count
        first = KILL_STREAK_FIRST
        step = KILL_STREAK_STEP
        if streak == first or (streak > first and streak % step == 0):
            self.particle_system.add_streak_text(
                x, y - 30, streak
            )

    def run(self):
        while self.running and self.player.active:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

        self.player_died = not self.player.active

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                self.quit_app = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    # Выход в стартовое меню (золото забега сохранится)
                    self.running = False

                if not self.game_paused and event.key == pygame.K_l:
                    self.request_element_menu()

                if not self.game_paused and event.key == pygame.K_g:
                    self.spawn_debug_legendary()

                if not self.game_paused and event.key == pygame.K_o:
                    self.spawn_debug_power_orbs()

                if not self.game_paused and event.key == pygame.K_t:
                    self.debug_force_run_events()

                # Передаем нажатия клавиш в меню улучшений
                if self.game_paused and self.upgrade_menu.active:
                    self.upgrade_menu.handle_keydown(event.key)

                if self.game_paused and self.element_menu.active:
                    self.element_menu.handle_keydown(event.key)

            # Передаем события мыши в меню улучшений
            elif self.game_paused and self.upgrade_menu.active:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.upgrade_menu.handle_mouse_click(
                        event.pos, event.button
                    )
                elif event.type == pygame.MOUSEMOTION:
                    self.upgrade_menu.handle_mouse_motion(event.pos)
            elif self.game_paused and self.element_menu.active:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.element_menu.handle_mouse_click(
                        event.pos, event.button
                    )
                elif event.type == pygame.MOUSEMOTION:
                    self.element_menu.handle_mouse_motion(event.pos)

    def update(self):
        """Обновление игры"""
        self.game_time = pygame.time.get_ticks() - self.start_time

        # Если игра на паузе (показ меню улучшений), не обновляем игровую логику
        if self.game_paused:
            return

        # Хитстоп: короткая заморозка всей логики (смерть элиты, бомба)
        if pygame.time.get_ticks() < self.hitstop_until:
            return

        # Обновление игрока
        if self.player.active:
            self.player.update(self)
            self.camera.follow(self.player.rect)
            if self.player.pending_level_up:
                self.player.pending_level_up = False
                self.particle_system.spawn_ring(
                    self.player.x, self.player.y, YELLOW
                )
                self.request_upgrade_menu()
            self.collision_system.update()

        # Тряска камеры пересчитывается раз за кадр
        self.camera.update()

        for enemy in self.enemy_manager.enemies[:]:
            if enemy.active:
                enemy.update(self)
            else:
                # Враг умер - удаляем из списка
                self.enemy_manager.enemies.remove(enemy)
                # enemy_died уже вызван в take_damage, так что не вызываем здесь

        # Пересобираем кэш активных врагов и spatial grid
        self.enemy_manager.despawn_far(self.player)
        self.enemy_manager.refresh_active()
        self.enemy_manager.rebuild_grid()

        # Обновление сфер опыта
        for orb in self.experience_orbs[:]:
            if orb.active:
                orb.update(self)
            else:
                self.experience_orbs.remove(orb)

        # Обновление предметов лута
        for loot in self.loot_items[:]:
            loot.update(self)
            if not loot.active:
                self.loot_items.remove(loot)

        # Обновление снарядов врагов
        for projectile in self.enemy_projectiles[:]:
            projectile.update(self)
            if not projectile.active:
                self.enemy_projectiles.remove(projectile)

        # Обновление системы частиц
        self.particle_system.update()

        # Просроченные строки лут-фида в HUD
        current_time = pygame.time.get_ticks()
        self.loot_notifications = [
            notification
            for notification in self.loot_notifications
            if notification.is_alive(current_time)
        ]

        # Спавн новых врагов: интервал задаёт сложность забега
        current_time = pygame.time.get_ticks()
        if (
            current_time - self.last_spawn_time
            > self.enemy_manager.effective_spawn_rate_ms()
        ):
            self.enemy_manager.spawn_enemy(
                current_level=self.player.level, player=self.player
            )
            self.last_spawn_time = current_time
            # Динамика рана: с 3-й минуты спавн может приходить пачками
            if random.random() < self.enemy_manager.spawn_pack_chance():
                self.enemy_manager.spawn_enemy(
                    current_level=self.player.level, player=self.player
                )

        # Спавн элитных врагов
        self.enemy_manager.try_spawn_elite(self.player, current_time)

        # Волны и случайные события (динамика рана)
        self.run_events.update(self, current_time)

    def draw(self):
        """Отрисовка игры"""
        self.draw_background()

        # Отрисовка сфер опыта
        for orb in self.experience_orbs:
            orb.draw(self.screen, self.camera)

        # Отрисовка предметов лута
        for loot in self.loot_items:
            loot.draw(self.screen, self.camera)

        # Отрисовка врагов
        for enemy in self.enemy_manager.enemies:
            enemy.draw(self.screen, self.camera)

        # Отрисовка снарядов врагов
        for projectile in self.enemy_projectiles:
            projectile.draw(self.screen, self.camera)

        # Отрисовка игрока
        if self.player.active:
            self.player.draw(self.screen, self.camera)

        # Отрисовка частиц (тексты урона и эффекты)
        self.particle_system.draw(self.screen, self.camera)

        # Отрисовка интерфейса
        self.hud.draw_ui()

        # Отрисовка меню улучшений (если активно, поверх всего)
        self.upgrade_menu.draw(self.screen)
        self.element_menu.draw(self.screen)

        pygame.display.flip()

    def draw_background(self):
        """Тайлинг фона по всей видимой области мира"""
        tile_w, tile_h = self.background.get_size()
        offset_x = self.camera.x % tile_w
        offset_y = self.camera.y % tile_h

        y = -offset_y
        while y < SCREEN_HEIGHT:
            x = -offset_x
            while x < SCREEN_WIDTH:
                self.screen.blit(self.background, (x, y))
                x += tile_w
            y += tile_h
