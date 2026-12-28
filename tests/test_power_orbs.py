from unittest.mock import patch

from entities.enemies import MimicChestEnemy, SlimeEnemy
from entities.enemy_rarity import Rarity
from entities.loot.coin import Coin
from entities.loot.power_orb import PowerOrb
from game import Game
from settings import (
    BOMB_RADIUS,
    POWER_ORB_DROP_CHANCE_NORMAL,
    POWER_ORB_ELITE_CHANCES,
    POWER_ORB_IDS,
    POWER_ORB_MIMIC_CHANCE,
    POWER_ORB_TYPES,
)


def kill_enemy(game, enemy):
    game.loot_items.clear()
    game.enemy_died(enemy)
    return [
        item for item in game.loot_items if isinstance(item, PowerOrb)
    ]


def test_chances_tables_sanity():
    # Все редкости элиток покрыты, мимик жирнее обычного моба
    assert set(POWER_ORB_ELITE_CHANCES) == {"rare", "epic", "legendary"}
    assert POWER_ORB_MIMIC_CHANCE > POWER_ORB_DROP_CHANCE_NORMAL > 0.0
    # В реестре 5 сфер, у мгновенных нет длительности
    assert len(POWER_ORB_IDS) == 5
    for orb_id in ("magnetism", "bomb"):
        assert POWER_ORB_TYPES[orb_id].duration_ms == 0


def test_normal_mob_rare_drop():
    game = Game()
    with patch("random.random", return_value=0.0):
        orbs = kill_enemy(game, SlimeEnemy(400, 300))
    assert len(orbs) == 1
    assert orbs[0].orb_id in POWER_ORB_IDS


def test_normal_mob_no_drop_when_missed():
    game = Game()
    with patch("random.random", return_value=0.99):
        orbs = kill_enemy(game, SlimeEnemy(400, 300))
    assert orbs == []


def test_elite_drop_chance_by_rarity():
    # Бросок 0.06: epic (8%) мимо, legendary (40%) дропает
    game = Game()
    epic = SlimeEnemy(400, 300)
    epic.apply_elite(Rarity.EPIC)
    with patch("random.random", return_value=0.3):
        assert kill_enemy(game, epic) == []

    legendary = SlimeEnemy(400, 300)
    legendary.apply_elite(Rarity.LEGENDARY)
    with patch("random.random", return_value=0.3):
        assert kill_enemy(game, legendary)


def test_mimic_chance_is_boosted():
    # Бросок 0.2: обычный моб (0.5%) мимо, мимик (30%) дропает
    game = Game()
    with patch("random.random", return_value=0.2):
        assert kill_enemy(game, SlimeEnemy(400, 300)) == []

    game = Game()
    with patch("random.random", return_value=0.2):
        orbs = kill_enemy(game, MimicChestEnemy(400, 300))
    assert len(orbs) == 1


def test_buff_orb_activates_buff():
    game = Game()
    player = game.player

    PowerOrb(400, 300, "power").apply(player, game)
    assert player.buffs.damage_multiplier() == 2.0
    # Мгновенных баффов не создаётся
    assert "magnetism" not in player.buffs.buffs

    PowerOrb(400, 300, "haste").apply(player, game)
    assert player.buffs.cooldown_multiplier() == 0.5

    PowerOrb(400, 300, "speed").apply(player, game)
    assert player.buffs.speed_multiplier() == 1.3


def test_magnetism_pulls_all_loot_from_any_distance():
    game = Game()
    player = game.player
    coin = Coin(player.rect.centerx + 2_000, player.rect.centery, 5)
    game.add_loot_item(coin)
    # За пределами обычного магнита лут стоит на месте
    x_before = coin.rect.centerx
    coin.update(game)
    assert coin.rect.centerx == x_before

    PowerOrb(400, 300, "magnetism").apply(player, game)

    assert coin.magnetized
    # После магнетизма лут летит к игроку с любой дистанции
    x_before = coin.rect.centerx
    coin.update(game)
    assert coin.rect.centerx < x_before


def test_magnetized_loot_is_collected():
    game = Game()
    player = game.player
    coin = Coin(player.rect.centerx + 2_000, player.rect.centery, 5)
    game.add_loot_item(coin)
    PowerOrb(400, 300, "magnetism").apply(player, game)

    # Подталкиваем лут до контакта: собирается как обычно
    coins_before = player.coins
    while coin.active:
        coin.update(game)
    assert not coin.active
    assert player.coins > coins_before


def test_bomb_damages_enemies_in_radius():
    game = Game()
    manager = game.enemy_manager
    close = SlimeEnemy(400, 300)
    far = SlimeEnemy(400 + BOMB_RADIUS * 2, 300)
    manager.enemies.extend([close, far])
    manager.rebuild_grid()
    killed_before = game.enemies_killed

    # Монеты с моба выпадают по шансу: фиксируем бросок для гарантии
    with patch("random.random", return_value=0.0):
        PowerOrb(400, 300, "bomb").apply(game.player, game)

    assert not close.active  # урон проходит через общий take_damage
    assert far.active
    assert game.enemies_killed == killed_before + 1
    # С убитого выпадает лут как обычно
    assert any(
        isinstance(item, Coin) for item in game.loot_items
    )


def test_bomb_skips_dead_enemies():
    game = Game()
    manager = game.enemy_manager
    dead = SlimeEnemy(400, 300)
    dead.active = False
    alive = SlimeEnemy(430, 300)
    manager.enemies.extend([dead, alive])
    manager.rebuild_grid()
    killed_before = game.enemies_killed

    PowerOrb(400, 300, "bomb").apply(game.player, game)

    assert dead.active is False
    assert not alive.active
    assert game.enemies_killed == killed_before + 1
