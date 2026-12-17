from entities.enemies import SlimeEnemy
from entities.enemy_rarity import Rarity
from settings import ELITE_SIZE_RATIO, MINION_SIZE_RATIO


def test_elite_is_bigger_than_regular_mob():
    base = SlimeEnemy(0, 0)
    elite = SlimeEnemy(0, 0)

    elite.apply_elite(Rarity.RARE)

    assert elite.rect.width == int(base.rect.width * ELITE_SIZE_RATIO)
    assert elite.rect.height == int(base.rect.height * ELITE_SIZE_RATIO)
    # Спрайт промасштабирован вместе с хитбоксом
    assert elite.sprite.get_width() == elite.rect.width
    assert elite.sprite.get_height() == elite.rect.height


def test_minion_proportional_to_grown_leader():
    game_pack_leader = SlimeEnemy(0, 0)
    game_pack_leader.apply_elite(Rarity.RARE)

    minion = SlimeEnemy(0, 0)
    minion.apply_minion(Rarity.RARE)

    assert minion.rect.width == int(
        game_pack_leader.rect.width * MINION_SIZE_RATIO
    )
