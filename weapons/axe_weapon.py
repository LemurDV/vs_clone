from settings import (
    AXE_MULTIPLIER_AXES,
    AXE_MULTIPLIER_COOLDOWN,
    AXE_MULTIPLIER_DAMAGE,
    AXE_MULTIPLIER_RANGE,
    WEAPON_AXE,
)
from weapons.types.axe_projectile import AXE_RADIUS, AxeProjectile
from weapons.weapon import Weapon, WeaponTypes


class AxeWeapon(Weapon):
    """Метательный топор-бумеранг: летит к врагам, пробивает их
    на пути туда и обратно, затем возвращается к хозяину"""

    def __init__(
        self,
        name=WEAPON_AXE,
        name_ui="Метательный топор",
        damage=6,
        cooldown=2000,
        weapon_type=WeaponTypes.PROJECTILE,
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
        self.projectiles = []
        self.max_projectiles = 1
        self.throw_speed = 6.0
        self.max_distance = 125

    def update(self, game):
        """По кулдауну метаем топоры, каждый кадр двигаем их и ищем попадания"""
        if self.can_attack():
            self.action_after_deal_damage()
            self.shoot(game.enemy_manager.active_enemies)

        owner_center = self.owner.rect.center
        grid = game.enemy_manager.spatial_grid
        for axe in self.projectiles[:]:
            axe.update_position(owner_center)
            for enemy in axe.find_hits(grid):
                self.add_enemy_to_hit(enemy)
            if axe.has_returned(owner_center):
                self.projectiles.remove(axe)

    def shoot(self, active_enemies):
        """Метаем топоры в сторону ближайших врагов"""
        axes_to_throw = (
            self.max_projectiles + self.projectile_bonus()
            - len(self.projectiles)
        )
        if axes_to_throw <= 0:
            return

        if not active_enemies:
            return

        nearest_enemies = sorted(
            active_enemies, key=lambda enemy: self.owner.distance_to(enemy)
        )[:axes_to_throw]

        for enemy in nearest_enemies:
            self.projectiles.append(
                AxeProjectile(
                    self.owner.rect.centerx,
                    self.owner.rect.centery,
                    enemy.rect.centerx,
                    enemy.rect.centery,
                    self.throw_speed,
                    self.max_distance,
                    radius=int(AXE_RADIUS * self.size_multiplier),
                )
            )

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        for axe in self.projectiles:
            axe.radius = int(axe.radius * multiplier)

    def draw(self, screen, camera):
        for axe in self.projectiles:
            axe.draw(screen, camera)

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage}, {self.max_projectiles} метательный топор: "
            f"пробивает всех на пути и возвращается, откат "
            f"{self.cooldown / 1000:.1f}с"
        )

    def get_level_up_description(self) -> str:
        parts = [f"Урон {self.damage + AXE_MULTIPLIER_DAMAGE}"]
        if (self.level + 1) % 2 == 0:
            parts.append(
                f"топоров {self.max_projectiles + AXE_MULTIPLIER_AXES}"
            )
        parts.append(f"дальность {self.max_distance + AXE_MULTIPLIER_RANGE}")
        parts.append(
            f"откат "
            f"{max(1200, self.cooldown - AXE_MULTIPLIER_COOLDOWN) / 1000:.1f}с"
        )
        return ", ".join(parts)

    def level_up(self):
        """Улучшение топора"""
        self.level += 1
        self.damage += AXE_MULTIPLIER_DAMAGE
        if self.level % 2 == 0:
            self.max_projectiles += AXE_MULTIPLIER_AXES
        self.max_distance += AXE_MULTIPLIER_RANGE
        self.cooldown = max(1200, self.cooldown - AXE_MULTIPLIER_COOLDOWN)
        return True
