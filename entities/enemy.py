import pygame

from assets.cache import get_image
from entities.enemy_rarity import ELITE_RARITIES
from entities.entity import Entity
from settings import (
    ELITE_AGGRO_RADIUS,
    ELITE_SIZE_RATIO,
    ENEMY_TYPES,
    GREEN,
    HIT_FLASH_DURATION_MS,
    MINION_DAMAGE_RATIO,
    MINION_HEALTH_RATIO,
    MINION_SIZE_RATIO,
    RED,
    SHAKE_CRIT_DURATION_MS,
    SHAKE_CRIT_INTENSITY,
)
from systems.effect_manager import EffectType, StatusEffect


class Enemy(Entity):
    """Базовый класс врага.

    Статы, спрайт, цвет и размер берутся из реестра ENEMY_TYPES[type_key];
    поведение (стрельба и т.п.) переопределяется в наследниках.
    """

    type_key = "slime"

    def __init__(self, x, y):
        type_data = ENEMY_TYPES[self.type_key]
        super().__init__(x, y, type_data.width, type_data.height, type_data.color)
        self.health = type_data.health
        self.max_health = type_data.health
        self.damage = type_data.damage
        self.experience_value = type_data.experience
        self.speed = type_data.speed
        self.last_attack_time = 0
        self.attack_cooldown = 1000  # ms
        self.sprite = get_image(type_data.sprite, (type_data.width, type_data.height))
        self.is_bleeding = False
        self.last_bleed_time = 0
        self.active_effects = {}

        # Элитность (в стиле Diablo III): редкость + аффиксы
        self.rarity = None
        self.affixes = []
        self.aggressive = False
        # Эскорт элиты (миньоны пака, призванные свитой) - подкраска кольцом
        self.escort_color = None
        # Предводитель пака: эскорт стоит до агра, агрится вместе с пачкой
        self.pack_leader = None
        # Джус: вспышка белым при получении урона
        self.hit_flash_until = 0
        self._flash_sprite = None

    @property
    def is_elite(self):
        return self.rarity is not None

    @property
    def display_name(self):
        """Имя в стиле Diablo III: аффиксы через дефис + тип моба.

        Обычный моб - просто тип ("Слизень"), элита -
        "Огненный-Телепортатор Слизень".
        """
        type_title = ENEMY_TYPES[self.type_key].title
        if not self.is_elite:
            return type_title

        affix_names = "-".join(affix.name for affix in self.affixes)
        return f"{affix_names} {type_title}"

    def apply_elite(self, rarity):
        """Сделать врага элитным: множители статов по редкости"""
        profile = ELITE_RARITIES[rarity]
        self.rarity = rarity
        self.health = int(self.health * profile.health_multiplier)
        self.max_health = int(self.max_health * profile.health_multiplier)
        self.damage = int(self.damage * profile.damage_multiplier)
        self.experience_value = int(
            self.experience_value * profile.experience_multiplier
        )
        # Элита визуально крупнее обычного моба
        self._scale_size(ELITE_SIZE_RATIO)

    def _scale_size(self, ratio):
        """Изменить размер спрайта и хитбокса, сохранив центр"""
        new_size = (
            max(1, int(self.rect.width * ratio)),
            max(1, int(self.rect.height * ratio)),
        )
        center = self.rect.center
        self.rect.size = new_size
        self.rect.center = center
        self.sprite = pygame.transform.scale(self.sprite, new_size)
        # Размер спрайта изменился - кэш вспышки больше не годится
        self._flash_sprite = None

    def apply_minion(self, rarity):
        """Миньон свиты элиты: часть множителей редкости, без элитности.

        Остаётся обычным врагом (rarity не ставится): без аффиксов,
        агрессии с радиусом и элитного дропа.
        """
        profile = ELITE_RARITIES[rarity]
        self.health = int(
            self.health * profile.health_multiplier * MINION_HEALTH_RATIO
        )
        self.max_health = int(
            self.max_health * profile.health_multiplier * MINION_HEALTH_RATIO
        )
        self.damage = int(
            self.damage * profile.damage_multiplier * MINION_DAMAGE_RATIO
        )
        self.experience_value = int(
            self.experience_value
            * profile.experience_multiplier
            * MINION_HEALTH_RATIO
        )

        # Миньон пропорционален подросшей элите: сначала элитный размер,
        # затем уменьшение до размера свиты
        self._scale_size(ELITE_SIZE_RATIO)
        self._scale_size(MINION_SIZE_RATIO)

    def update(self, game):
        """Обновление врага"""
        if not self.active:
            return

        self.update_statuses(game)

        # Аффиксы тикуют даже пока элита стоит на месте
        for affix in self.affixes:
            affix.on_update(self, game)

        # Движение к игроку
        player = game.player
        if player and player.active:
            # Элита и её эскорт стоят на месте, пока игрок не войдёт
            # в радиус агрессии; агрится вся пачка разом
            if (self.is_elite or self.escort_color) and not self.aggressive:
                if self.distance_to(player) <= ELITE_AGGRO_RADIUS:
                    self._aggro_pack(game)
                else:
                    return

            self.chase_and_attack(player)

    def _aggro_pack(self, game):
        """Агрить всю пачку элиты: предводителя и весь эскорт"""
        self.aggressive = True
        leader = self.pack_leader if self.pack_leader else self
        for enemy in game.enemy_manager.enemies:
            if enemy is leader or enemy.pack_leader is leader:
                enemy.aggressive = True

    def chase_and_attack(self, player):
        """Преследование игрока и контактная атака"""
        dx = player.rect.centerx - (self.x + self.rect.width / 2)
        dy = player.rect.centery - (self.y + self.rect.height / 2)

        # Нормализация направления
        distance = max(0.1, (dx**2 + dy**2) ** 0.5)
        step = self.speed * self.speed_factor()
        dx = (dx / distance) * step
        dy = (dy / distance) * step

        self.move(dx, dy)

        # Проверка атаки
        if self.check_collision(player):
            self.attack(player)

    def speed_factor(self) -> float:
        """Множитель скорости от статусов (SLOW от позёмки)"""
        effect = self.active_effects.get(EffectType.SLOW)
        if effect:
            return effect.speed_factor
        return 1.0

    def apply_effect(self, effect: StatusEffect, player=None) -> None:
        effect.start_time = pygame.time.get_ticks()

        # Легендарки расширяют кап стаков (Гнездо и др.): кап
        # синхронизируется с каноническим значением каждого нанесения
        extra_stacks = (
            player.legendary_extra_stacks(effect.effect_type)
            if player is not None
            else 0
        )
        if extra_stacks:
            effect.max_stack_count += extra_stacks
            effect.max_damage_per_tick = (
                effect.base_damage_per_tick * effect.max_stack_count
            )

        # Легендарки удлиняют статусы (Гнилые лёгкие и др.)
        duration_mult = (
            player.legendary_duration_multiplier(effect.effect_type)
            if player is not None
            else 1.0
        )
        effect.duration = int(effect.duration * duration_mult)

        existing_effect: StatusEffect = self.active_effects.get(
            effect.effect_type
        )

        if existing_effect:
            existing_effect.max_stack_count = effect.max_stack_count
            existing_effect.max_damage_per_tick = effect.max_damage_per_tick
            if (
                existing_effect.current_stack_count
                == existing_effect.max_stack_count
            ):
                pass
            else:
                existing_effect.current_stack_count += 1
                # Стак N = база урона тика x N, не выше капа эффекта
                existing_effect.damage_per_tick = min(
                    existing_effect.base_damage_per_tick
                    * existing_effect.current_stack_count,
                    effect.max_damage_per_tick,
                )
                # Полный стак - событие для билдовых легендарок (шок)
                if (
                    existing_effect.current_stack_count
                    == existing_effect.max_stack_count
                    and player is not None
                ):
                    player.on_stacks_filled(self, existing_effect)
            existing_effect.duration = effect.duration
        else:
            self.active_effects.update({effect.effect_type: effect})

    def update_statuses(self, game):
        if not self.active_effects:
            return

        current_time = pygame.time.get_ticks()

        for effect_type in list(self.active_effects.keys()):
            effect = self.active_effects[effect_type]

            if current_time - effect.start_time > effect.duration:
                self.active_effects.pop(effect_type)
                continue

            if current_time - effect.last_tick_time > effect.tick_interval:
                effect.last_tick_time = current_time
                # Легендарные свойства меняют урон тика (Двойной тик)
                tick_damage = int(
                    effect.damage_per_tick
                    * game.player.legendary_dot_multiplier()
                )
                self.take_damage(
                    amount=tick_damage,
                    game=game,
                    color=effect.color,
                    source="dot",
                )

    def draw(self, screen, camera):
        """Отрисовка врага"""
        if self.is_elite:
            self.draw_aura(screen, camera)
        if self.escort_color:
            self.draw_escort_mark(screen, camera)
        if pygame.time.get_ticks() < self.hit_flash_until:
            screen.blit(self._get_flash_sprite(), camera.apply(self.rect))
        else:
            screen.blit(self.sprite, camera.apply(self.rect))
        self.draw_health_bar(screen, camera)

    def _get_flash_sprite(self):
        """Белая копия спрайта для вспышки урона (кэшируется)"""
        if self._flash_sprite is None:
            flash = self.sprite.copy()
            flash.fill((255, 255, 255), special_flags=pygame.BLEND_ADD)
            self._flash_sprite = flash
        return self._flash_sprite

    def draw_escort_mark(self, screen, camera):
        """Подкраска эскорта элиты: кольцо цвета редкости под спрайтом"""
        radius = self.rect.width // 2 + 5
        mark_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(
            mark_surface, (*self.escort_color, 90), (radius, radius), radius
        )
        center = camera.apply_point(*self.rect.center)
        screen.blit(
            mark_surface,
            (center[0] - radius, center[1] - radius),
        )

    def draw_aura(self, screen, camera):
        """Цветная аура элиты под спрайтом"""
        profile = ELITE_RARITIES[self.rarity]
        radius = profile.aura_radius + self.rect.width // 2
        aura_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(
            aura_surface, (*profile.color, 60), (radius, radius), radius
        )
        center = camera.apply_point(*self.rect.center)
        screen.blit(
            aura_surface,
            (center[0] - radius, center[1] - radius),
        )

    def draw_health_bar(self, screen, camera):
        """Отрисовка полоски здоровья"""
        if self.health < self.max_health:
            bar_width = self.rect.width
            bar_height = 3
            bar_x = self.rect.x
            bar_y = self.rect.y - 5

            pygame.draw.rect(
                screen,
                RED,
                (*camera.apply_point(bar_x, bar_y), bar_width, bar_height),
            )
            health_width = (self.health / self.max_health) * bar_width
            pygame.draw.rect(
                screen,
                GREEN,
                (*camera.apply_point(bar_x, bar_y), health_width, bar_height),
            )

    def attack(self, player):
        """Атака игрока"""
        current_time = pygame.time.get_ticks()
        if current_time - self.last_attack_time > self.attack_cooldown:
            player.take_damage(self.damage)
            self.last_attack_time = current_time

    def take_damage(
        self, amount, game, is_critical=False, color=RED, source="direct"
    ):
        """Получение урона; source - источник ("dot"/"pulse"/"direct")

        Источник нужен билдовым легендаркам (Трупный взрыв: взрывается
        только смерть от дота; иерархия без каскадов).
        """
        self.health -= amount

        now = pygame.time.get_ticks()
        self.hit_flash_until = now + HIT_FLASH_DURATION_MS

        game.particle_system.add_damage_text(
            self.rect.centerx,
            self.rect.top - 15,
            int(amount),
            color,
            is_critical,
        )
        # Джус: искра в точке урона + микро-тряска на крите
        game.particle_system.spawn_hit_sparks(
            self.rect.centerx, self.rect.centery, color
        )
        if is_critical:
            game.camera.shake(
                SHAKE_CRIT_INTENSITY, SHAKE_CRIT_DURATION_MS
            )

        for affix in self.affixes:
            affix.on_take_damage(self, game, amount)

        if self.health <= 0:
            for affix in self.affixes:
                affix.on_death(self, game)
            if game:
                game.enemy_died(self, source)
            self.destroy()
            return True
        return False
