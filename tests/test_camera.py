import math

from game import Game
from settings import (
    DESPAWN_DISTANCE,
    SPAWN_MAX_DISTANCE,
    SPAWN_MIN_DISTANCE,
)
from systems.camera import Camera


def test_camera_follows_player_when_far_from_origin():
    game = Game()
    game.player.move(10000, -5000)
    game.update()

    assert game.camera.x == game.player.rect.centerx - 400
    assert game.camera.y == game.player.rect.centery - 300


def test_player_can_leave_initial_screen_area():
    game = Game()
    game.player.move(10000, 10000)
    game.update()

    assert game.player.rect.centerx > 10000
    assert game.player.rect.centery > 10000


def test_spawn_is_ring_around_player():
    game = Game()
    game.player.move(5000, 5000)

    for _ in range(50):
        game.enemy_manager.spawn_enemy(
            current_level=game.player.level, player=game.player
        )
        enemy = game.enemy_manager.enemies[-1]
        distance = enemy.distance_to(game.player)

        # Спавнится угол прямоугольника, центр чуть дальше кольца
        assert SPAWN_MIN_DISTANCE - 30 <= distance <= SPAWN_MAX_DISTANCE + 30


def test_despawn_far_removes_distant_enemies():
    game = Game()
    game.enemy_manager.enemies.clear()

    game.enemy_manager.spawn_enemy(
        current_level=game.player.level, player=game.player
    )
    game.enemy_manager.enemies[0].move(10, 10)

    far_x = game.player.rect.centerx + DESPAWN_DISTANCE + 100
    far_y = game.player.rect.centery
    from entities.enemies import BatEnemy

    far = BatEnemy(x=far_x, y=far_y)
    game.enemy_manager.enemies.append(far)

    game.enemy_manager.despawn_far(game.player)

    assert far not in game.enemy_manager.enemies
    assert len(game.enemy_manager.enemies) == 1


def test_draw_does_not_crash_far_from_origin():
    game = Game()
    game.player.move(12345, -6789)
    game.enemy_manager.spawn_enemy(
        current_level=game.player.level, player=game.player
    )
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    game.update()

    game.draw()


def test_camera_apply_point():
    camera = Camera()
    camera.x, camera.y = 100, 50

    assert camera.apply_point(150, 80) == (50, 30)
    rect_center = camera.apply_point(100, 50)
    assert rect_center == (0, 0)
    assert math.isclose(camera.apply_point(0, 0)[0], -100)
