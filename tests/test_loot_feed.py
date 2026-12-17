from entities.loot.coin import Coin
from entities.loot.health_potion import HealthPotion
from entities.loot.material_drop import MaterialDrop
from game import Game
from settings import LOOT_NOTIFICATION_LIFETIME


def test_material_pickup_adds_hud_notification():
    game = Game()
    drop = MaterialDrop(400, 300, "scraps_epic")

    drop.apply(game.player, game)

    notification = game.loot_notifications[-1]
    assert notification.text == "Фиолетовые тряпки"
    assert notification.icon.get_size() == (20, 20)


def test_coin_pickup_stacks_above_head_not_in_feed():
    game = Game()
    Coin(400, 300, value=3).apply(game.player, game)
    Coin(400, 300, value=5).apply(game.player, game)

    # Золото не попадает в лут-фид, а стакается над головой игрока
    feed_texts = [note.text for note in game.loot_notifications]
    assert not any("Золото" in text for text in feed_texts)
    assert game.particle_system.gold_text.text == "+8"
    assert game.particle_system.gold_text_value == 8


def test_potion_pickup_not_in_feed():
    game = Game()
    potion = HealthPotion(400, 300)

    potion.apply(game.player, game)

    assert not game.loot_notifications


def test_notification_lives_twice_as_long_as_head_popup():
    # Всплывающий текст над головой живёт 2500 мс, лут-фид - вдвое дольше
    assert LOOT_NOTIFICATION_LIFETIME == 2 * 2500


def test_notifications_expire():
    game = Game()
    drop = MaterialDrop(400, 300, "scraps_rare")
    drop.apply(game.player, game)
    assert game.loot_notifications

    born_time = game.loot_notifications[0].born_time
    game.loot_notifications[0].born_time = born_time - LOOT_NOTIFICATION_LIFETIME
    game.update()

    assert not game.loot_notifications
