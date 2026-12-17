import random

from elements.fire_element import FireElement
from entities import Enemy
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
        """Элементы героя: огонь поджигает негорящего врага с шансом.

        Урон тика горения - доля от урона оружия, нанёсшего удар.
        Горящего врага элемент повторно не поджигает (не набивает
        стаки сам себе); собственные шансы оружий работают как раньше.
        """
        if EffectType.BURN in enemy.active_effects:
            return

        for element in self.player.elements:
            if isinstance(element, FireElement):
                if random.random() < element.burn_chance:
                    base_damage = max(
                        1, int(weapon.get_damage() * element.burn_damage_ratio)
                    )
                    effect = self.effect_manager.create_burn_effect(
                        source_weapon=weapon, base_damage=base_damage
                    )
                    enemy.apply_effect(effect)

    def deal_damage(self, enemy, damage):
        if not enemy.active:
            return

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

    def apply_weapon_effects(self, enemy: Enemy, weapon):
        if weapon.causes_bleeding_chance:
            if random.random() < weapon.causes_bleeding_chance:
                effect = self.effect_manager.create_bleed_effect(
                    source_weapon=weapon,
                )
                enemy.apply_effect(effect)

        if weapon.causes_burn_chance:
            if random.random() < weapon.causes_burn_chance:
                effect = self.effect_manager.create_burn_effect(
                    source_weapon=weapon,
                )
                enemy.apply_effect(effect)

        if weapon.causes_poison_chance:
            if random.random() < weapon.causes_poison_chance:
                effect = self.effect_manager.create_poison_effect(
                    source_weapon=weapon,
                )
                enemy.apply_effect(effect)
