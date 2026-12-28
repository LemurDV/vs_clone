import random

from elements.blood_element import BloodElement
from elements.fire_element import FireElement
from elements.toxic_element import ToxicElement
from elements.water_element import WaterElement
from entities import Enemy
from settings import (
    RED,
    WATER_SPLASH_RADIUS,
    WATER_SPLASH_RATIO,
)
from systems.effect_manager import EffectManager, EffectType


class CollisionSystem:
    """Применение урона по врагам, накопленным оружиями в hit_enemies"""

    def __init__(self, game):
        self.game = game
        self.player = game.player
        self.effect_manager = EffectManager()

    def update(self):
        for weapon in self.game.player.weapons.values():
            if not weapon.hit_enemies:
                continue

            self.deal_damage_to_enemies(
                enemies=weapon.hit_enemies,
                weapon=weapon,
            )
            self.actions_after_deal_damage(weapon=weapon)

    def actions_after_deal_damage(self, weapon):
        if self.player.vampire and len(weapon.hit_enemies) > 0:
            self.make_vampire(weapon=weapon)
        weapon.action_after_deal_damage()
        weapon.reset_hit_enemies()

    def make_vampire(self, weapon):
        total_vampire = len(weapon.hit_enemies) * self.player.vampire
        self.player.heal(total_vampire)
        self.game.particle_system.add_heal_text(
            x=self.player.x,
            y=self.player.y,
            heal=total_vampire,
        )

    def deal_damage_to_enemies(self, enemies: list[Enemy], weapon) -> None:
        for enemy in enemies:
            self.deal_damage(enemy=enemy, damage=weapon.get_damage())
            if enemy.active:
                self.apply_weapon_effects(enemy, weapon)
                self.apply_element_effects(enemy, weapon)

    def apply_element_effects(self, enemy: Enemy, weapon):
        """Элементы героя: эффекты за попадание оружием.

        Огонь поджигает, токсик отравляет, кровь вызывает
        кровотечение и лечит долю урона удара. Статусный элемент
        не набивает стаки сам себе: горящего/отравленного/
        кровоточащего врага повторно не обрабатывает этим же
        элементом. Собственные шансы оружий работают как раньше.
        """
        for element in self.player.elements:
            if isinstance(element, FireElement):
                self._apply_fire_element(enemy, weapon, element)
            elif isinstance(element, ToxicElement):
                self._apply_toxic_element(enemy, weapon, element)
            elif isinstance(element, BloodElement):
                self._apply_blood_element(enemy, weapon, element)
            elif isinstance(element, WaterElement):
                self._apply_water_element(enemy, weapon, element)

    def _apply_fire_element(self, enemy: Enemy, weapon, element):
        if EffectType.BURN in enemy.active_effects:
            return

        if random.random() < element.burn_chance:
            base_damage = max(
                1, int(weapon.get_damage() * element.burn_damage_ratio)
            )
            effect = self.effect_manager.create_burn_effect(
                source_weapon=weapon, base_damage=base_damage
            )
            enemy.apply_effect(effect, self.player)

    def _apply_toxic_element(self, enemy: Enemy, weapon, element):
        if EffectType.POISON in enemy.active_effects:
            return

        if random.random() < element.poison_chance:
            damage_per_tick = max(
                1, int(weapon.get_damage() * element.poison_damage_ratio)
            )
            effect = self.effect_manager.create_poison_effect(
                source_weapon=weapon, damage_per_tick=damage_per_tick
            )
            enemy.apply_effect(effect, self.player)

    def _apply_blood_element(self, enemy: Enemy, weapon, element):
        if EffectType.BLEED not in enemy.active_effects:
            if random.random() < element.bleed_chance:
                damage_per_tick = max(
                    1, int(weapon.get_damage() * element.bleed_damage_ratio)
                )
                effect = self.effect_manager.create_bleed_effect(
                    source_weapon=weapon, damage_per_tick=damage_per_tick
                )
                enemy.apply_effect(effect, self.player)

        # Лечение за каждое попадание: доля урона удара, минимум 1 HP
        heal = max(1, int(weapon.get_damage() * element.heal_ratio))
        self.player.heal(heal)
        self.game.particle_system.add_heal_text(
            x=self.player.x,
            y=self.player.y,
            heal=heal,
        )

    def _enemies_near(self, x, y, radius) -> list[Enemy]:
        """Живые враги в точном круге (grid даёт только кандидатов)"""
        candidates = self.game.enemy_manager.spatial_grid.query(x, y, radius)
        return [
            candidate
            for candidate in candidates
            if candidate.active
            and (candidate.rect.centerx - x) ** 2 + (candidate.rect.centery - y) ** 2
            <= radius**2
        ]

    def _apply_water_element(self, enemy: Enemy, weapon, element):
        """Всплеск: урон соседям вокруг цели (сама цель уже получила удар)"""
        if random.random() >= element.splash_chance:
            return

        x, y = enemy.rect.center
        splash_damage = max(1, int(weapon.get_damage() * WATER_SPLASH_RATIO))
        for neighbor in self._enemies_near(x, y, WATER_SPLASH_RADIUS):
            if neighbor is enemy:
                continue
            neighbor.take_damage(splash_damage, self.game)

    def deal_damage(self, enemy, damage):
        if not enemy.active:
            return

        # Легендарные свойства и баффы сфер силы меняют базовый урон до крита
        damage *= self.player.legendary_damage_multiplier(enemy)
        damage *= self.player.buffs.damage_multiplier()
        is_critical = random.random() < self.player.critical_chance
        if is_critical:
            damage *= self.player.critical_damage
            if self.player.crit_vampire:
                # Вампиризм от критов: лечение за каждый критический удар
                self.player.heal(self.player.crit_vampire)
                self.game.particle_system.add_heal_text(
                    x=self.player.x,
                    y=self.player.y,
                    heal=self.player.crit_vampire,
                )

        enemy.take_damage(int(damage), self.game, is_critical)

    def deal_pulse_damage(self, x, y, radius, damage, color=RED):
        """AoE-пульс билд-механик (Пульс жизни, Трупный взрыв и др.)

        Урон идёт напрямую в take_damage: не критует, не проходит через
        легендарный множитель урона и баффы (изоляция билдов), а
        источник "pulse" не триггерит взрывы (нет каскадов).
        """
        for enemy in self._enemies_near(x, y, radius):
            enemy.take_damage(damage, self.game, color=color, source="pulse")

    def apply_weapon_effects(self, enemy: Enemy, weapon):
        if weapon.causes_bleeding_chance:
            if random.random() < weapon.causes_bleeding_chance:
                effect = self.effect_manager.create_bleed_effect(
                    source_weapon=weapon,
                )
                enemy.apply_effect(effect, self.player)

        if weapon.causes_burn_chance:
            if random.random() < weapon.causes_burn_chance:
                effect = self.effect_manager.create_burn_effect(
                    source_weapon=weapon,
                )
                enemy.apply_effect(effect, self.player)

        if weapon.causes_poison_chance:
            if random.random() < weapon.causes_poison_chance:
                effect = self.effect_manager.create_poison_effect(
                    source_weapon=weapon,
                )
                enemy.apply_effect(effect, self.player)
