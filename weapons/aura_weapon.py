import pygame

from settings import (
    AURA_MULTIPLIER_DAMAGE,
    AURA_MULTIPLIER_RADIUS,
    ENEMY_HALF_SIZE_MARGIN,
    PURPLE,
    WEAPON_AURA,
)
from weapons.weapon import Weapon, WeaponTypes


class AuraWeapon(Weapon):
    def __init__(
        self,
        name=WEAPON_AURA,
        name_ui="Аура",
        damage=2,
        cooldown=800,
        weapon_type=WeaponTypes.AURA,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
    ):
        super().__init__(
            name=name,
            name_ui=name_ui,
            damage=damage,
            cooldown=cooldown,
            weapon_type=weapon_type,
            causes_bleeding_chance=causes_bleeding_chance,
            causes_burn_chance=causes_burn_chance,
            causes_poison_chance=causes_poison_chance,
        )
        self.radius = 50
        self.color = PURPLE

    def update(self, game):
        """Поиск врагов в радиусе ауры по кулдауну"""
        if not self.can_attack():
            return
        self.action_after_deal_damage()

        player = self.owner
        grid = game.enemy_manager.spatial_grid
        candidates = grid.query(
            player.rect.centerx,
            player.rect.centery,
            self.radius + ENEMY_HALF_SIZE_MARGIN,
        )
        for enemy in candidates:
            if self.is_collision(enemy=enemy):
                self.add_enemy_to_hit(enemy=enemy)

    def is_collision(self, enemy) -> bool:
        if enemy.active and self.owner.distance_to(enemy) <= self.radius:
            return True
        return False

    def get_base_description(self) -> str:
        return f"Урон {self.damage} по площади, радиус {self.radius}"

    def get_level_up_description(self) -> str:
        return (
            f"Урон {self.damage + AURA_MULTIPLIER_DAMAGE}, "
            f"радиус {self.radius + AURA_MULTIPLIER_RADIUS} "
            f"(+{AURA_MULTIPLIER_RADIUS})"
        )

    def draw(self, screen, camera):
        """Отрисовка ауры"""
        if self.owner and self.owner.active:
            # Прозрачная аура
            aura_surface = pygame.Surface(
                (self.radius * 2, self.radius * 2), pygame.SRCALPHA
            )
            pygame.draw.circle(
                aura_surface,
                (*self.color, 100),
                (self.radius, self.radius),
                self.radius,
            )
            screen.blit(
                aura_surface,
                camera.apply_point(
                    self.owner.rect.centerx - self.radius,
                    self.owner.rect.centery - self.radius,
                ),
            )

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        self.radius = int(self.radius * multiplier)

    def level_up(self):
        """Улучшение оружия"""
        self.level += 1
        self.increase_damage()
        self.increase_radius()
        return True

    def increase_damage(self):
        self.damage += AURA_MULTIPLIER_DAMAGE

    def increase_radius(self):
        self.radius += AURA_MULTIPLIER_RADIUS
