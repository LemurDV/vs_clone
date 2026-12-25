from elements import BloodElement
from entities.player import Player
from systems.evolution_manager import WeaponEvolutionManager
from upgrades import (
    CooldownUpgrade,
    CriticalChanceUpgrade,
    CriticalDamageUpgrade,
    DamageUpgrade,
    ExpBoostUpgrade,
    HealthUpgrade,
    HPRegenUpgrade,
    LaserBeamUpgrade,
    LightningBallUpgrade,
    MagnetRadiusUpgrade,
    ProjectileUpgrade,
    RingOfFireUpgrade,
    ScytheUpgrade,
    SizeUpgrade,
    SpeedUpgrade,
    VampireUpgrade,
)
from upgrades.passives import CoinUpgrade
import upgrades.upgrade_manager as upgrade_manager_module
from upgrades.upgrade_manager import UpgradeManager
from weapons import LaserBeamWeapon, LightningBallWeapon
from weapons.axe_weapon import AxeWeapon
from weapons.magic_bullet_weapon import MagicBulletWeapon
from weapons.ring_of_fire_weapon import RingOfFireWeapon
from weapons.scythe import ScytheWeapon


def fresh_player():
    return Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())


def names(upgrades):
    return sorted(u.name for u in upgrades)


def test_full_pool_for_fresh_player():
    manager = UpgradeManager()
    player = fresh_player()

    pool = manager.available_upgrades(player)
    assert len(pool) == 19, names(pool)
    assert all(not isinstance(u, CoinUpgrade) for u in pool)
    assert len(manager.get_random_upgrades(count=3, player=player)) == 3


def test_weapon_slots_full_only_owned_weapons(monkeypatch):
    manager = UpgradeManager()
    player = fresh_player()
    player.add_weapon(ScytheWeapon())
    player.add_weapon(MagicBulletWeapon())
    monkeypatch.setattr(upgrade_manager_module, "MAX_WEAPONS", 2)

    pool = manager.available_upgrades(player)
    weapon_upgrades = [u for u in pool if u.weapon_name]
    assert {u.weapon_name for u in weapon_upgrades} == {
        "scythe",
        "magic_bullet",
    }
    assert len(pool) == 14  # 2 оружия + 12 пассивок


def test_all_weapons_owned_pool_contains_everything(monkeypatch):
    manager = UpgradeManager()
    player = fresh_player()
    for weapon_class in (
        ScytheWeapon,
        MagicBulletWeapon,
        RingOfFireWeapon,
        LaserBeamWeapon,
        LightningBallWeapon,
        AxeWeapon,
    ):
        player.add_weapon(weapon_class())
    monkeypatch.setattr(upgrade_manager_module, "MAX_WEAPONS", 6)

    pool = manager.available_upgrades(player)
    assert len(pool) == 18, names(pool)


def test_everything_maxed_gives_coin_upgrade(monkeypatch):
    manager = UpgradeManager()
    player = fresh_player()
    for weapon_class in (
        ScytheWeapon,
        MagicBulletWeapon,
        RingOfFireWeapon,
        LaserBeamWeapon,
        LightningBallWeapon,
        AxeWeapon,
    ):
        weapon = weapon_class()
        weapon.level = weapon.max_level
        player.add_weapon(weapon)
    monkeypatch.setattr(upgrade_manager_module, "MAX_WEAPONS", 6)
    for _ in range(5):
        player.add_upgrade(DamageUpgrade())
        player.add_upgrade(HealthUpgrade())
        player.add_upgrade(MagnetRadiusUpgrade())
        player.add_upgrade(ExpBoostUpgrade())
        player.add_upgrade(HPRegenUpgrade())
        player.add_upgrade(SpeedUpgrade())
        player.add_upgrade(CriticalChanceUpgrade())
        player.add_upgrade(CriticalDamageUpgrade())
        player.add_upgrade(VampireUpgrade())
        player.add_upgrade(SizeUpgrade())
        player.add_upgrade(CooldownUpgrade())
    for _ in range(2):
        player.add_upgrade(ProjectileUpgrade())

    pool = manager.available_upgrades(player)
    assert len(pool) == 1 and isinstance(pool[0], CoinUpgrade)


def test_coin_upgrade_doubles_multiplier():
    player = fresh_player()
    base = player.coin_multiplier
    player.add_upgrade(CoinUpgrade())

    assert player.coin_multiplier == base * 2


def test_vampire_and_crits_are_passives():
    player = fresh_player()
    assert player.vampire == 0  # дефолтного вампиризма больше нет
    player.add_upgrade(VampireUpgrade())
    assert player.vampire == 1

    assert player.critical_chance == 0.0  # базового крита больше нет
    player.add_upgrade(CriticalChanceUpgrade())
    assert abs(player.critical_chance - 0.05) < 1e-9

    assert player.critical_damage == 1.5
    player.add_upgrade(CriticalDamageUpgrade())
    assert abs(player.critical_damage - 1.6) < 1e-9


def test_scythe_evolution_via_blood_element():
    player = fresh_player()
    scythe = ScytheWeapon()
    player.add_weapon(scythe)
    player.add_element(BloodElement())

    assert "blood_scythe" in player.weapons
    assert "scythe" not in player.weapons
    assert player.weapons["blood_scythe"].level == scythe.level
    assert not player.evolution_manager.check_evolutions(player)


def test_cooldown_passive_reduces_weapon_cooldowns():
    player = fresh_player()
    base = player.cooldown_multiplier

    player.add_upgrade(CooldownUpgrade())
    player.add_upgrade(CooldownUpgrade())

    assert abs(player.cooldown_multiplier - (base - 0.06)) < 1e-9


def test_projectile_passive_caps_at_two_levels():
    player = fresh_player()

    player.add_upgrade(ProjectileUpgrade())
    player.add_upgrade(ProjectileUpgrade())
    assert player.bonus_projectiles == 2

    # Третий уровень не предлагается пулом - максимум 2
    pool = UpgradeManager().available_upgrades(player)
    assert not any(isinstance(u, ProjectileUpgrade) for u in pool)


def test_default_passive_max_level_stays_five():
    assert CooldownUpgrade().max_level == 5
