import math

from settings import (
    KNIVES_MAX_PROJECTILES,
    KNIVES_MULTIPLIER_COOLDOWN,
    KNIVES_MULTIPLIER_DAMAGE,
    WEAPON_KNIVES,
)
from weapons.types.knife_projectile import KnifeProjectile
from weapons.weapon import Weapon, WeaponTypes


# Фиксированные направления броска (экранная ось Y вниз): нож с номером N
# всегда летит в N-е направление - новые ножи не смещают старые
KNIFE_DIRECTIONS = [
    (1.0, 0.0),                                          # восток
    (-1.0, 0.0),                                         # запад
    (0.0, -1.0),                                         # север
    (0.0, 1.0),                                          # юг
    (math.cos(-math.pi / 4), math.sin(-math.pi / 4)),    # северо-восток
    (math.cos(3 * math.pi / 4), math.sin(3 * math.pi / 4)),    # юго-запад
    (math.cos(-3 * math.pi / 4), math.sin(-3 * math.pi / 4)),  # северо-запад
    (math.cos(math.pi / 4), math.sin(math.pi / 4)),      # юго-восток
    (math.cos(-math.pi / 8), math.sin(-math.pi / 8)),    # между востоком и СВ
    (math.cos(7 * math.pi / 8), math.sin(7 * math.pi / 8)),    # между западом и ЮЗ
    (math.cos(-5 * math.pi / 8), math.sin(-5 * math.pi / 8)),  # между севером и СЗ
    (math.cos(3 * math.pi / 8), math.sin(3 * math.pi / 8)),    # между югом и ЮВ
]


class KnifeWeapon(Weapon):
    """Метательные ножи: летят по прямой в фиксированных направлениях
    (первый - на восток), без наведения; пробивают всех врагов на пути."""

    def __init__(
        self,
        name=WEAPON_KNIVES,
        name_ui="Метательные ножи",
        damage=3,
        cooldown=600,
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
        self.knife_speed = 9.0
        self.max_distance = 300

    def update(self, game):
        """По кулдауну бросаем ножи, каждый кадр двигаем их и ищем попадания"""
        if self.can_attack():
            self.action_after_deal_damage()
            self.throw_knives()

        for knife in self.projectiles[:]:
            knife.update_position()
            if not knife.active:
                self.projectiles.remove(knife)
                continue
            for enemy in knife.find_hits(game.enemy_manager.spatial_grid):
                self.add_enemy_to_hit(enemy)

    def throw_knives(self):
        """Бросаем ножи по фиксированным направлениям: нож с номером N
        летит в N-е направление списка (восток первым), направление
        фиксируется в момент броска, дальше нож летит по прямой"""
        knives_to_throw = (
            self.max_projectiles + self.projectile_bonus()
            - len(self.projectiles)
        )
        for index in range(max(0, knives_to_throw)):
            dx, dy = KNIFE_DIRECTIONS[index % len(KNIFE_DIRECTIONS)]
            self.projectiles.append(
                KnifeProjectile(
                    self.owner.rect.centerx,
                    self.owner.rect.centery,
                    self.owner.rect.centerx + dx * self.max_distance,
                    self.owner.rect.centery + dy * self.max_distance,
                    self.knife_speed,
                    self.max_distance,
                )
            )

    def draw(self, screen, camera):
        for knife in self.projectiles:
            knife.draw(screen, camera)

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage}, {self.max_projectiles} нож по прямой, "
            f"пробивает всех на пути, откат {self.cooldown} мс"
        )

    def get_level_up_description(self) -> str:
        next_knives = self.max_projectiles + 1
        parts = [f"Урон {self.damage + KNIVES_MULTIPLIER_DAMAGE}"]
        if (self.level + 1) % 2 == 0 and next_knives <= KNIVES_MAX_PROJECTILES:
            parts.append(f"ножей {next_knives}")
        parts.append(f"откат {self.cooldown - KNIVES_MULTIPLIER_COOLDOWN} мс")
        return ", ".join(parts)

    def level_up(self):
        """Улучшение ножей: урон, темп бросков и количество ножей"""
        self.level += 1
        self.damage += KNIVES_MULTIPLIER_DAMAGE
        if (
            self.level % 2 == 0
            and self.max_projectiles < KNIVES_MAX_PROJECTILES
        ):
            self.max_projectiles += 1
        self.cooldown = max(300, self.cooldown - KNIVES_MULTIPLIER_COOLDOWN)
        return True
