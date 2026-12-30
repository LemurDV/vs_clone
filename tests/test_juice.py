import pygame

from entities.enemies import SlimeEnemy
from entities.enemy_rarity import Rarity
from game import Game
from systems.camera import Camera
from systems.particle_system import ParticleSystem


def kill(game, enemy):
    enemy.take_damage(10_000, game)


def test_death_burst_spawns_particles():
    game = Game()
    before = len(game.particle_system.particles)

    kill(game, SlimeEnemy(400, 300))

    assert len(game.particle_system.particles) > before


def test_elite_death_sets_hitstop_and_more_particles():
    game = Game()
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.RARE)

    kill(game, slime)

    assert game.hitstop_until > pygame.time.get_ticks()
    # Бёрст элиты заметно жирнее обычного (8 частиц)
    assert len(game.particle_system.particles) >= 12


def test_particle_cap_limits_total():
    game = Game()
    system = game.particle_system

    for _ in range(100):
        system.spawn_burst(0, 0, (255, 0, 0))

    from settings import PARTICLE_MAX_COUNT

    assert len(system.particles) <= PARTICLE_MAX_COUNT


def test_camera_shake_decays_to_zero():
    camera = Camera()
    camera.shake(5, 200)
    assert camera.shake_intensity == 5

    camera.shake_end_time = pygame.time.get_ticks() - 1
    camera.update()

    assert camera.shake_intensity == 0.0
    assert camera._offset == (0, 0)


def test_camera_shake_does_not_stack():
    camera = Camera()
    camera.shake(3, 100)
    camera.shake(6, 500)

    assert camera.shake_intensity == 6


def test_camera_shake_respects_master_switch(monkeypatch):
    import systems.camera as camera_module

    monkeypatch.setattr(camera_module, "JUICE_ENABLED", False)
    camera = Camera()
    camera.shake(5, 200)

    assert camera.shake_intensity == 0.0


def test_hitstop_respects_master_switch(monkeypatch):
    import game as game_module

    monkeypatch.setattr(game_module, "JUICE_ENABLED", False)
    game = Game()
    game.request_hitstop(100)

    assert game.hitstop_until == 0


def test_kill_streak_counts_within_window_and_resets_after():
    game = Game()
    now = pygame.time.get_ticks()

    game.track_kill_streak(0, 0)
    game.last_kill_time = now - 500
    game.track_kill_streak(0, 0)
    assert game.kill_streak_count == 2

    # Окно серии вышло - счёт начинается заново
    game.last_kill_time = now - 10_000
    game.track_kill_streak(0, 0)
    assert game.kill_streak_count == 1


def test_kill_streak_shows_popup_at_milestones():
    game = Game()
    now = pygame.time.get_ticks()
    game.kill_streak_count = 4
    game.last_kill_time = now

    game.track_kill_streak(400, 300)

    texts = [text.text for text in game.particle_system.damage_texts]
    assert "СЕРИЯ ×5" in texts


def test_kill_streak_no_popup_between_milestones():
    game = Game()
    now = pygame.time.get_ticks()
    game.kill_streak_count = 6
    game.last_kill_time = now

    game.track_kill_streak(400, 300)

    texts = [text.text for text in game.particle_system.damage_texts]
    assert not any("СЕРИЯ" in text for text in texts)


def test_streak_text_grows_with_tier():
    system = ParticleSystem()
    system.add_streak_text(0, 0, 5)
    small = system.damage_texts[-1].surface.get_height()

    system.add_streak_text(0, 0, 40)
    big = system.damage_texts[-1].surface.get_height()

    assert big > small


def test_hit_flash_activates_on_damage():
    game = Game()
    slime = SlimeEnemy(400, 300)

    slime.take_damage(1, game)

    assert slime.hit_flash_until > pygame.time.get_ticks()


def test_hit_flash_not_active_for_fresh_enemy():
    slime = SlimeEnemy(400, 300)

    assert slime.hit_flash_until == 0


def test_hit_sparks_spawn_on_damage():
    game = Game()
    before = len(game.particle_system.particles)

    SlimeEnemy(400, 300).take_damage(1, game)

    assert len(game.particle_system.particles) > before


def test_level_up_ring_spawns_particles():
    game = Game()
    before = len(game.particle_system.particles)

    game.particle_system.spawn_ring(game.player.x, game.player.y, (255, 220, 80))

    from settings import LEVEL_UP_RING_COUNT

    assert len(game.particle_system.particles) == before + LEVEL_UP_RING_COUNT


def test_juice_off_blocks_all_spawns(monkeypatch):
    import systems.particle_system as module

    monkeypatch.setattr(module, "JUICE_ENABLED", False)
    system = ParticleSystem()

    system.spawn_burst(0, 0, (255, 0, 0))
    system.spawn_ring(0, 0, (255, 0, 0))
    system.spawn_wave(0, 0, (0, 255, 0), 100, 50)
    system.add_streak_text(0, 0, 10)
    system.spawn_pickup_sparks(0, 0, (255, 0, 0))

    assert system.particles == []
    assert system.waves == []
    assert system.damage_texts == []


def test_pulse_wave_expires_after_lifetime():
    game = Game()
    system = game.particle_system

    system.spawn_wave(0, 0, (0, 255, 0), 100, 50)
    assert len(system.waves) == 1

    wave = system.waves[0]
    wave.creation_time = pygame.time.get_ticks() - 100
    system.update()

    assert system.waves == []


def test_wave_count_is_capped():
    game = Game()
    system = game.particle_system

    for _ in range(20):
        system.spawn_wave(0, 0, (0, 255, 0), 100, 10_000)

    from settings import WAVE_MAX_COUNT

    assert len(system.waves) == WAVE_MAX_COUNT


def test_life_pulse_spawns_green_wave():
    game = Game()
    player = game.player
    player.legendary_powers = {"life_pulse"}
    player.take_damage(10)
    before = len(player.game.particle_system.waves)

    player.heal(5)

    assert len(game.particle_system.waves) == before + 1


def test_wave_draw_does_not_crash():
    game = Game()
    game.particle_system.spawn_wave(
        game.player.x, game.player.y, (0, 255, 0), 150, 450
    )

    game.particle_system.draw(game.screen, game.camera)
