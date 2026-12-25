import pygame

from settings import (
    ENEMY_HALF_SIZE_MARGIN,
    PURPLE,
    RING_OF_FIRE_MULTIPLIER_DAMAGE,
    RING_OF_FIRE_MULTIPLIER_RADIUS,
    WEAPON_RING_OF_FIRE,
)
from weapons.weapon import Weapon, WeaponTypes


class RingOfFireWeapon(Weapon):
    WEAPON_TYPE = WeaponTypes.AURA

    def __init__(
        self,
        name=WEAPON_RING_OF_FIRE,
        name_ui="Кольцо пламени",
        damage=2,
        cooldown=800,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
    ):
        super().__init__(
            name=name,
            name_ui=name_ui,
            damage=damage,
            cooldown=cooldown,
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
            f"Урон {self.damage + RING_OF_FIRE_MULTIPLIER_DAMAGE}, "
            f"радиус {self.radius + RING_OF_FIRE_MULTIPLIER_RADIUS} "
            f"(+{RING_OF_FIRE_MULTIPLIER_RADIUS})"
        )

    def draw(self, screen, camera):
        """Отрисовка кольца пламени"""
        if self.owner and self.owner.active:
            # Прозрачное кольцо
            ring_surface = pygame.Surface(
                (self.radius * 2, self.radius * 2), pygame.SRCALPHA
            )
            pygame.draw.circle(
                ring_surface,
                (*self.color, 100),
                (self.radius, self.radius),
                self.radius,
            )
            screen.blit(
                ring_surface,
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
        self.damage += RING_OF_FIRE_MULTIPLIER_DAMAGE

    def increase_radius(self):
        self.radius += RING_OF_FIRE_MULTIPLIER_RADIUS
