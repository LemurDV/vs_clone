import random

from entities import Enemy
from systems.effect_manager import EffectManager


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

    def deal_damage(self, enemy, damage):
        if not enemy.active:
            return

        is_critical = random.random() < self.player.critical_chance
        if is_critical:
            damage *= self.player.critical_damage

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
