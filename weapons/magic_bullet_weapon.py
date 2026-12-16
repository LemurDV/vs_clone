from settings import (
    MAGIC_BULLET_MULTIPLIER_BULLETS,
    MAGIC_BULLET_MULTIPLIER_COOLDOWN,
    MAGIC_BULLET_MULTIPLIER_DAMAGE,
    WEAPON_MAGIC_BULLET,
)
from weapons.types.projectile import Projectile
from weapons.weapon import Weapon, WeaponTypes


class MagicBulletWeapon(Weapon):
    def __init__(
        self,
        name=WEAPON_MAGIC_BULLET,
        name_ui="Магическая пуля",
        damage=7,
        cooldown=1000,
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
        self.max_projectiles = 3
        self.bullet_speed: float = 6.0

    def update(self, game):
        """По кулдауну стреляем, каждый кадр двигаем пули и ищем попадания"""
        if self.can_attack():
            self.action_after_deal_damage()
            self.shoot(game.enemy_manager.active_enemies)

        for bullet in self.projectiles[:]:
            bullet.update()

            if not bullet.active:
                self.projectiles.remove(bullet)
                continue

            if bullet.is_collision():
                self.add_enemy_to_hit(enemy=bullet.target)
                bullet.active = False

    def shoot(self, active_enemies):
        """Выстрел пулями к ближайшим врагам"""
        if not active_enemies:
            return

        # Сколько пуль можем выпустить
        bullets_to_shoot = (
            self.max_projectiles + self.projectile_bonus()
            - len(self.projectiles)
        )

        if bullets_to_shoot <= 0:
            return

        # Берем ближайших врагов (максимум столько, сколько пуль можем выпустить)
        enemies_by_distance = sorted(
            active_enemies, key=lambda e: self.owner.distance_to(e)
        )[:bullets_to_shoot]

        # Создаем пули
        for enemy in enemies_by_distance:
            bullet = Projectile(
                self.owner.rect.centerx,
                self.owner.rect.centery,
                enemy,
                self.get_damage(),
            )
            bullet.radius = int(bullet.radius * self.size_multiplier)

            self.projectiles.append(bullet)

    def apply_size_multiplier(self, multiplier: float):
        super().apply_size_multiplier(multiplier)
        for bullet in self.projectiles:
            bullet.radius = int(bullet.radius * multiplier)

    def draw(self, screen, camera):
        """Отрисовка пуль"""
        for bullet in self.projectiles:
            bullet.draw(screen, camera)

    def get_base_description(self) -> str:
        return (
            f"Урон {self.damage}, {self.max_projectiles} пули по ближайшим "
            f"врагам, откат {self.cooldown} мс"
        )

    def get_level_up_description(self) -> str:
        return (
            f"Урон {self.damage + MAGIC_BULLET_MULTIPLIER_DAMAGE}, "
            f"пуль {self.max_projectiles + MAGIC_BULLET_MULTIPLIER_BULLETS}, "
            f"откат {self.cooldown - MAGIC_BULLET_MULTIPLIER_COOLDOWN} мс"
        )

    def level_up(self):
        """Улучшение оружия"""
        self.level += 1
        # if self.level % 3 == 0:
        #     self.max_projectiles += MAGIC_BULLET_MULTIPLIER_BULLETS
        self.max_projectiles += MAGIC_BULLET_MULTIPLIER_BULLETS
        self.damage += MAGIC_BULLET_MULTIPLIER_DAMAGE
        self.cooldown -= MAGIC_BULLET_MULTIPLIER_COOLDOWN
        return True
