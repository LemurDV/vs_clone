from loguru import logger
import pygame

from assets.cache import get_image
from entities.entity import Entity
from settings import (
    BASE_EXPERIENCE,
    BLUE,
    BOMB_DAMAGE_PLAYER_RATIO,
    BOMB_RADIUS,
    DOT_TICK_MULTIPLIER,
    EXPERIENCE_MULTIPLIER,
    GOLD_MAGNATE_MULTIPLIER,
    GREEN,
    LEVEL_UP_HEAL_PERCENT,
    MAGNET_RADIUS,
    PLAYER_HEALTH,
    PLAYER_SPEED,
    RED,
)
from systems.buff_manager import BuffManager


class Player(Entity):
    def __init__(
        self,
        x: int,
        y: int,
        sprite_path: str = "assets/characters/wizard.jpg",
    ):
        self.radius = 19
        super().__init__(
            x - self.radius,
            y - self.radius,
            self.radius * 2,
            self.radius * 2,
            BLUE,
        )
        self.speed = PLAYER_SPEED
        self.health = PLAYER_HEALTH
        self.max_health = PLAYER_HEALTH
        # Регенерация задаётся деревом прокачки, по умолчанию её нет
        self.hp_regen = 0
        self.vampire = 0
        # Лечение за криты (у Разбойника): HP за каждый критический удар
        self.crit_vampire = 0
        self.last_regent_time = 0
        self.coins = 0
        self.coin_multiplier = 1.0
        self.materials: dict[str, int] = {}
        self.gems: dict[str, int] = {}
        # Предметы экипировки, собранные за забег
        self.run_inventory: list = []
        self.experience = 0
        self.experience_needed = BASE_EXPERIENCE
        self.experience_multiplier = EXPERIENCE_MULTIPLIER
        self.level = 1
        self.base_damage = 2.5
        # Базовый шанс крита нулевой: крит берётся из прокачки и пассивок
        self.critical_chance = 0.0
        self.critical_damage = 1.5
        self.magnet_radius = MAGNET_RADIUS
        self.size_multiplier = 1.0
        # Снижение кулдаунов оружия (шлем): 1.0 - без снижения
        self.cooldown_multiplier = 1.0
        # Бонусные снаряды оружию (поножи): +1 каждые 5 уровней прокачки
        self.bonus_projectiles = 0
        self.exp_boost = 1
        self.damage_multiplier = 1.0
        self.weapons = {}
        self.upgrades = []
        self.elements = []
        # Активные баффы сфер силы (см. plans/2026-12-28-power-orbs.md)
        self.buffs = BuffManager()
        self.sprite = get_image(sprite_path, (40, 50))

        # Флаги повышения уровня: ждём выбор улучшения / есть необработанный левелап
        self.waiting_for_upgrade = False
        self.pending_level_up = False

        # Легендарные свойства надетых предметов: id эффектов из
        # settings.legendary_powers (заполняется apply_legendary_powers)
        self.legendary_powers: set[str] = set()
        # Ссылка на игру для хуков легендарных свойств (задаётся в update)
        self.game = None
        # Стаки Снежного кома: счётчик убийств рана
        self.snowball_stacks = 0
        # Феникс: ревив за ран уже потрачен
        self.phoenix_used = False

    def update(self, game):
        """Обновление игрока"""
        # Ссылка на игру для хуков легендарных свойств (Феникс и др.)
        self.game = game
        # Баффы сфер силы живут от game_time: пауза не тратит длительность
        self.buffs.update(game.game_time)
        # Если ждем выбора улучшения - не обновляем движение
        if not self.waiting_for_upgrade:
            self.handle_input()

        self.update_weapons(game)
        self.update_statuses(game)
        self.check_level_up()

    def draw(self, screen, camera):
        """Отрисовка игрока"""
        screen.blit(self.sprite, camera.apply(self.rect))
        # pygame.draw.circle(screen, self.color, self.rect.center, self.radius)

        # Отрисовка оружия
        for weapon in self.weapons.values():
            weapon.draw(screen, camera)
        # Отрисовка здоровья
        self.draw_health_bar(screen, camera)

    def draw_health_bar(self, screen, camera):
        """Отрисовка полоски здоровья"""
        bar_width = 50
        bar_height = 5
        bar_x = self.rect.centerx - bar_width // 2
        bar_y = self.rect.top - 10

        # Фон полоски
        pygame.draw.rect(
            screen,
            RED,
            (*camera.apply_point(bar_x, bar_y), bar_width, bar_height),
        )
        # Здоровье
        health_width = (self.health / self.max_health) * bar_width
        pygame.draw.rect(
            screen,
            GREEN,
            (*camera.apply_point(bar_x, bar_y), health_width, bar_height),
        )

    def handle_input(self):
        """Обработка ввода игрока"""
        # Бафф скорости (сфера скорости) ускоряет передвижение
        speed = self.speed * self.buffs.speed_multiplier()
        keys = pygame.key.get_pressed()
        dx, dy = 0, 0

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += speed
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += speed

        # Нормализация диагонального движения
        if dx != 0 and dy != 0:
            dx *= 0.7071  # 1/√2
            dy *= 0.7071

        self.move(dx, dy)

    def update_weapons(self, game):
        """Обновление оружия"""
        for weapon in self.weapons.values():
            weapon.update(game=game)

    def update_statuses(self, game):
        if self.hp_regen:
            self.hp_regenerate(game.particle_system)

    def add_weapon(self, weapon):
        """Добавление оружия"""
        weapon.owner = self
        # Новое оружие получает уже накопленный множитель размера
        weapon.apply_size_multiplier(self.size_multiplier)
        self.weapons.update({weapon.name: weapon})

    def increase_weapon_size(self, multiplier: float):
        """Увеличить коллизионные модели всего оружия"""
        self.size_multiplier *= multiplier
        for weapon in self.weapons.values():
            weapon.apply_size_multiplier(multiplier)

    def add_upgrade(self, upgrade):
        """Добавление улучшения"""
        upgrade.apply(self)
        self.upgrades.append(upgrade)

    def add_element(self, element):
        self.elements.append(element)
        element.apply(self)

    def take_damage(self, amount):
        """Получение урона"""
        self.on_damage_taken()
        self.health -= amount
        if self.health <= 0:
            # Легендарка может перехватить смерть (Феникс)
            if self.on_lethal_damage(self.game):
                return False
            self.destroy()
            return True
        return False

    # --- Хуки легендарных свойств (см. план legendary-powers) ---

    def legendary_damage_multiplier(self, enemy) -> float:
        """Множитель урона от легендарных свойств (1.0 - нет эффектов)"""
        return 1.0

    def legendary_dot_multiplier(self) -> float:
        """Множитель урона тиков дотов от легендарных свойств"""
        if "double_tick" in self.legendary_powers:
            return DOT_TICK_MULTIPLIER
        return 1.0

    def legendary_coin_multiplier(self) -> float:
        """Множитель стоимости выпадающих монет от легендарных свойств"""
        if "gold_magnate" in self.legendary_powers:
            return GOLD_MAGNATE_MULTIPLIER
        return 1.0

    def on_enemy_killed(self):
        """Событие убийства врага для легендарных свойств"""

    def on_damage_taken(self):
        """Событие получения урона для легендарных свойств"""

    def on_coin_picked(self, value: int):
        """Событие подбора монеты для легендарных свойств"""
        if "gold_heal" in self.legendary_powers:
            # Золотое здоровье: 1 монета = 1 HP
            self.heal(value)

    def on_lethal_damage(self, game) -> bool:
        """Перехват смертельного урона; True - игрок выжил"""
        return False

    # --- Мгновенные сферы силы (см. план power-orbs) ---

    def magnetize_all_loot(self, game):
        """Сфера магнетизма: весь лут на карте летит к герою"""
        for item in game.loot_items:
            item.magnetized = True

    def explode_bomb(self, game, x: int, y: int):
        """Сфера взрыва: большой урон всем врагам вокруг точки подбора.

        Урон идёт через общий take_damage: лут, киллы и легендарные
        хуки убийств срабатывают как обычно.
        """
        damage = int(BOMB_DAMAGE_PLAYER_RATIO * self.get_damage())
        candidates = game.enemy_manager.spatial_grid.query(x, y, BOMB_RADIUS)
        for enemy in candidates:
            if not enemy.active:
                continue
            distance_squared = (
                (enemy.rect.centerx - x) ** 2 + (enemy.rect.centery - y) ** 2
            )
            if distance_squared <= BOMB_RADIUS**2:
                enemy.take_damage(damage, game)

    def add_experience(self, amount):
        """Добавление опыта"""
        self.experience += int(amount * self.exp_boost)

    def add_coin(self, value: int):
        self.coins += value

    def add_material(self, material_id: str, amount: int = 1):
        self.materials[material_id] = self.materials.get(material_id, 0) + amount

    def add_gem(self, gem_id: str, amount: int = 1):
        self.gems[gem_id] = self.gems.get(gem_id, 0) + amount

    def increase_coin_multiplier(self, multiplier: float):
        self.coin_multiplier *= multiplier

    def heal(self, amount: int):
        self.health = min(self.max_health, self.health + amount)

    def check_level_up(self):
        """Проверка повышения уровня"""
        if (
            self.experience >= self.experience_needed
            and not self.waiting_for_upgrade
        ):
            self.level_up()

    def level_up(self):
        """Повышение уровня"""
        self.level += 1
        if self.level % 5 == 0:
            self.experience_multiplier += 0.2
            self.increase_damage_multiplier()
        self.experience = 0
        self.experience_needed = int(
            self.experience_needed * self.experience_multiplier
        )
        # С уровнем HP не растёт, лечение - часть от максимального запаса
        self.health = min(
            self.max_health,
            self.health + int(self.max_health * LEVEL_UP_HEAL_PERCENT),
        )
        self.waiting_for_upgrade = True
        self.pending_level_up = True
        logger.info(f"Уровень повышен! Текущий уровень: {self.level}")

    def hp_regenerate(self, particle_system):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_regent_time > 5_000:
            self.last_regent_time = pygame.time.get_ticks()
            self.heal(self.hp_regen)
            particle_system.add_heal_text(
                x=self.x, y=self.y, heal=self.hp_regen
            )

    def complete_level_up(self):
        """Завершение повышения уровня"""
        self.waiting_for_upgrade = False

    def get_damage(self):
        """Получение урона с учетом множителей"""
        return self.base_damage * self.damage_multiplier

    def increase_damage(self, value: int):
        self.base_damage = self.base_damage + value

    def increase_magnet_radius(self, value: int):
        self.magnet_radius += value

    def increase_exp_boost(self, value: int):
        self.exp_boost += value

    def increase_hp_regeneration(self, value: int):
        self.hp_regen += value

    def increase_critical_chance(self, value: float):
        self.critical_chance += value

    def increase_critical_damage(self, value: float):
        self.critical_damage += value

    def increase_vampire(self, value: int):
        self.vampire += value

    def increase_damage_multiplier(self):
        self.damage_multiplier += 0.1
