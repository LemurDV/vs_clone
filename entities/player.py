from loguru import logger
import pygame

from assets.cache import get_image
from entities.entity import Entity
from settings import (
    BASE_EXPERIENCE,
    BLOOD_DRINKER_HEAL,
    BLUE,
    BOMB_BURST_COUNT,
    BOMB_BURST_LIFETIME_MS,
    BOMB_BURST_SIZE,
    BOMB_BURST_SPEED_MAX,
    BOMB_DAMAGE_PLAYER_RATIO,
    BOMB_RADIUS,
    CORPSE_BURST_DAMAGE,
    CORPSE_BURST_RADIUS,
    DOT_NEST_EXTRA_STACKS,
    DOT_TICK_MULTIPLIER,
    EXPERIENCE_MULTIPLIER,
    GOLD_MAGNATE_MULTIPLIER,
    GREEN,
    HEAL_MIGHT_MULTIPLIER,
    HEAL_PULSE_COOLDOWN_MS,
    HEAL_PULSE_RADIUS,
    HEAL_PULSE_RATIO,
    HITSTOP_BOMB_MS,
    LEVEL_UP_HEAL_PERCENT,
    MAGNET_RADIUS,
    MUSCLE_DAMAGE_PER_HP,
    ORANGE,
    OVERFLOW_COOLDOWN_MS,
    OVERFLOW_RADIUS,
    OVERFLOW_RATIO,
    PLAYER_HEALTH,
    PLAYER_SPEED,
    POISON,
    PULSE_WAVE_DURATION_MS,
    RED,
    REGEN_HASTE_DIVISOR,
    REGEN_INTERVAL_MS,
    ROTTEN_LUNGS_DURATION_MULTIPLIER,
    SHAKE_BOMB_DURATION_MS,
    SHAKE_BOMB_INTENSITY,
    SHAKE_PLAYER_DAMAGE_DURATION_MS,
    SHAKE_PLAYER_DAMAGE_INTENSITY,
    TOXIC_SHOCK_TICKS,
)
from systems.buff_manager import BuffManager
from systems.effect_manager import EffectType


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
        # Пульс жизни: копилка лечения между пульсами (кап частоты).
        # Метки = -COOLDOWN: первое лечение пульсит сразу, без ожидания
        self.pulse_pending_heal = 0
        self.last_pulse_time = -HEAL_PULSE_COOLDOWN_MS
        # Перелив: копилка избыточного лечения (кап частоты, свой аккумулятор)
        self.overflow_pending_heal = 0
        self.last_overflow_time = -OVERFLOW_COOLDOWN_MS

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
        # Джус: короткая тряска при получении урона
        game = self.game
        if game is not None:
            game.camera.shake(
                SHAKE_PLAYER_DAMAGE_INTENSITY,
                SHAKE_PLAYER_DAMAGE_DURATION_MS,
            )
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

    def legendary_heal_multiplier(self) -> float:
        """Множитель входящего лечения от легендарных свойств"""
        if "heal_might" in self.legendary_powers:
            return HEAL_MIGHT_MULTIPLIER
        return 1.0

    def legendary_extra_stacks(self, effect_type: EffectType) -> int:
        """Дополнительные стаки статуса от легендарных свойств"""
        if (
            effect_type in (EffectType.POISON, EffectType.BLEED, EffectType.BURN)
            and "dot_nest" in self.legendary_powers
        ):
            return DOT_NEST_EXTRA_STACKS
        return 0

    def legendary_duration_multiplier(self, effect_type: EffectType) -> float:
        """Множитель длительности статусов от легендарных свойств"""
        if (
            effect_type in (EffectType.POISON, EffectType.BLEED, EffectType.BURN)
            and "rotten_lungs" in self.legendary_powers
        ):
            return ROTTEN_LUNGS_DURATION_MULTIPLIER
        return 1.0

    def legendary_pulse_damage_multiplier(self) -> float:
        """Множитель урона билд-пульсов (пульс жизни, перелив)"""
        if "muscle_mass" in self.legendary_powers:
            bonus_hp = max(0, self.max_health - PLAYER_HEALTH)
            return 1.0 + bonus_hp * MUSCLE_DAMAGE_PER_HP
        return 1.0

    def on_enemy_killed(self, enemy=None, source: str = "direct"):
        """Событие убийства врага для легендарных свойств"""
        if source == "dot" and "corpse_burst" in self.legendary_powers:
            self.corpse_burst(enemy)
        if "blood_drinker" in self.legendary_powers and enemy is not None:
            # Кровопийца: враг умер с активным кровотечением - лечение
            if EffectType.BLEED in enemy.active_effects:
                self.heal(BLOOD_DRINKER_HEAL)

    def on_damage_taken(self):
        """Событие получения урона для легендарных свойств"""

    def on_coin_picked(self, value: int):
        """Событие подбора монеты для легендарных свойств"""
        if "gold_heal" in self.legendary_powers:
            # Золотое здоровье: 1 монета = 1 HP
            self.heal(value)

    def on_heal(self, amount: int):
        """Событие фактического восстановления HP для легендарных свойств"""
        if "life_pulse" not in self.legendary_powers:
            return
        game = self.game
        if game is None:
            return
        now = pygame.time.get_ticks()
        # Аккумулятор: лечение чаще капа копится и пульсит накопленным
        self.pulse_pending_heal += amount
        if now - self.last_pulse_time < HEAL_PULSE_COOLDOWN_MS:
            return
        damage = int(
            self.pulse_pending_heal
            * HEAL_PULSE_RATIO
            * self.legendary_pulse_damage_multiplier()
        )
        self.pulse_pending_heal = 0
        self.last_pulse_time = now
        if damage <= 0:
            return
        pulse_x, pulse_y = self.rect.center
        game.particle_system.spawn_wave(
            pulse_x, pulse_y, GREEN, HEAL_PULSE_RADIUS, PULSE_WAVE_DURATION_MS
        )
        game.collision_system.deal_pulse_damage(
            pulse_x, pulse_y, HEAL_PULSE_RADIUS, damage
        )

    def on_heal_overflow(self, amount: int):
        """Событие избыточного лечения (сверх полного HP) - Перелив"""
        if "overflow" not in self.legendary_powers:
            return
        game = self.game
        if game is None:
            return
        now = pygame.time.get_ticks()
        # Свой аккумулятор: переливы чаще капа копятся и взрываются
        self.overflow_pending_heal += amount
        if now - self.last_overflow_time < OVERFLOW_COOLDOWN_MS:
            return
        damage = int(
            self.overflow_pending_heal
            * OVERFLOW_RATIO
            * self.legendary_pulse_damage_multiplier()
        )
        self.overflow_pending_heal = 0
        self.last_overflow_time = now
        if damage <= 0:
            return
        pulse_x, pulse_y = self.rect.center
        game.particle_system.spawn_wave(
            pulse_x, pulse_y, GREEN, OVERFLOW_RADIUS, PULSE_WAVE_DURATION_MS
        )
        game.collision_system.deal_pulse_damage(
            pulse_x, pulse_y, OVERFLOW_RADIUS, damage
        )

    def on_stacks_filled(self, enemy, effect):
        """Событие заполнения последнего стака статуса - Токсический шок"""
        if "toxic_shock" not in self.legendary_powers:
            return
        if effect.effect_type != EffectType.POISON:
            return
        game = self.game
        if game is None:
            return
        damage = int(effect.base_damage_per_tick * TOXIC_SHOCK_TICKS)
        enemy.take_damage(damage, game, color=POISON, source="shock")

    def corpse_burst(self, enemy):
        """Трупный взрыв: убитый дотом враг взрывается ядом вокруг"""
        game = self.game
        if game is None or enemy is None:
            return
        x, y = enemy.rect.center
        game.particle_system.spawn_wave(
            x, y, POISON, CORPSE_BURST_RADIUS, PULSE_WAVE_DURATION_MS
        )
        game.collision_system.deal_pulse_damage(
            x, y, CORPSE_BURST_RADIUS, CORPSE_BURST_DAMAGE, POISON
        )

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
        # Джус: тряска, хитстоп и огненный бёрст на взрыве сферы
        game.camera.shake(SHAKE_BOMB_INTENSITY, SHAKE_BOMB_DURATION_MS)
        game.request_hitstop(HITSTOP_BOMB_MS)
        game.particle_system.spawn_burst(
            x,
            y,
            ORANGE,
            count=BOMB_BURST_COUNT,
            speed_max=BOMB_BURST_SPEED_MAX,
            lifetime_ms=BOMB_BURST_LIFETIME_MS,
            size=BOMB_BURST_SIZE,
        )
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
        """Лечение: множители легендарок, кламп к max HP и хуки
        фактического восстановления (Пульс жизни) и избытка (Перелив)"""
        amount = int(amount * self.legendary_heal_multiplier())
        actual = min(amount, self.max_health - self.health)
        if actual <= 0:
            # Лечение целиком ушло в перелив
            self.on_heal_overflow(amount)
            return
        self.health += actual
        self.on_heal(actual)
        if actual < amount:
            # Хвост сверх клампа - тоже перелив
            self.on_heal_overflow(amount - actual)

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
        self.heal(int(self.max_health * LEVEL_UP_HEAL_PERCENT))
        self.waiting_for_upgrade = True
        self.pending_level_up = True
        logger.info(f"Уровень повышен! Текущий уровень: {self.level}")

    def hp_regenerate(self, particle_system):
        interval = REGEN_INTERVAL_MS
        if "regen_haste" in self.legendary_powers:
            # Ускоренный метаболизм: реген тикает вдвое чаще
            interval //= REGEN_HASTE_DIVISOR
        current_time = pygame.time.get_ticks()
        if current_time - self.last_regent_time > interval:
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
