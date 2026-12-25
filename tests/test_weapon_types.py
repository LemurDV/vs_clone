from ui.weapon_type_icons import TYPE_COLORS, draw_weapon_type_icon
from weapons import (
    AxeWeapon,
    FrostAuraWeapon,
    KnifeWeapon,
    LaserBeamWeapon,
    LightningBallWeapon,
    MagicBulletWeapon,
    RailgunWeapon,
    RingOfFireWeapon,
    ScytheWeapon,
    SpikeRingWeapon,
)
from weapons.weapon import WeaponTypes


def test_weapon_categories():
    """Категории оружий: снаряды, ауры (непрерывные эффекты), лучи,
    ближний бой"""
    assert MagicBulletWeapon.WEAPON_TYPE is WeaponTypes.PROJECTILE
    assert KnifeWeapon.WEAPON_TYPE is WeaponTypes.PROJECTILE
    assert LightningBallWeapon.WEAPON_TYPE is WeaponTypes.PROJECTILE

    assert RingOfFireWeapon.WEAPON_TYPE is WeaponTypes.AURA
    assert SpikeRingWeapon.WEAPON_TYPE is WeaponTypes.AURA
    assert FrostAuraWeapon.WEAPON_TYPE is WeaponTypes.AURA

    assert LaserBeamWeapon.WEAPON_TYPE is WeaponTypes.BEAM
    assert RailgunWeapon.WEAPON_TYPE is WeaponTypes.BEAM

    assert AxeWeapon.WEAPON_TYPE is WeaponTypes.MELEE
    assert ScytheWeapon.WEAPON_TYPE is WeaponTypes.MELEE



def test_weapon_type_read_from_class_attribute():
    """Экземпляр берёт категорию из класс-атрибута, параметр не нужен"""
    weapon = RingOfFireWeapon()
    assert weapon.weapon_type is WeaponTypes.AURA


def test_every_type_has_color_and_draws():
    """У каждой категории есть цвет и отрисовка микро-иконки не падает"""
    import pygame

    screen = pygame.display.get_surface()
    for weapon_type in WeaponTypes:
        assert weapon_type in TYPE_COLORS
        draw_weapon_type_icon(screen, weapon_type, 10, 10)
