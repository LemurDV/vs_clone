import pygame

from meta.save import MetaSave
from settings import MATERIAL_SYNTHESIS_CHAIN, MATERIAL_SYNTHESIS_RATE
from ui.salvage_menu import SalvageMenu
from ui.synthesis_menu import MaterialSynthesisMenu


def make_meta(tmp_path):
    return MetaSave(str(tmp_path / "meta_save.json"))


def test_synthesis_converts_five_to_one(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_common"] = 7

    assert meta.synthesize_material("scraps_common")

    assert meta.materials["scraps_common"] == 2
    assert meta.materials["scraps_rare"] == 1


def test_synthesis_batch_converts_all_possible(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_rare"] = 13

    # 13 // 5 = 2 обмена, остаток 3 остаётся
    assert meta.synthesize_material("scraps_rare", times=2)

    assert meta.materials["scraps_rare"] == 3
    assert meta.materials["scraps_epic"] == 2


def test_synthesis_full_chain_reaches_legendary(tmp_path):
    meta = make_meta(tmp_path)
    # 25 белых = 5 синих, 5 синих = 1 фиолетовая
    meta.materials["scraps_common"] = 25

    for _ in range(5):
        assert meta.synthesize_material("scraps_common")
    assert meta.materials["scraps_common"] == 0
    assert meta.materials["scraps_rare"] == 5

    # Ровно 5 синих = 1 фиолетовая
    assert meta.synthesize_material("scraps_rare")
    assert meta.materials["scraps_epic"] == 1
    assert meta.materials["scraps_rare"] == 0

    # 1 фиолетовой мало до вершины: нужен полный обмен 5:1
    assert not meta.synthesize_material("scraps_epic")
    meta.materials["scraps_epic"] = 5
    assert meta.synthesize_material("scraps_epic")
    assert meta.materials["scraps_legendary"] == 1


def test_synthesis_insufficient_fails_unchanged(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_common"] = MATERIAL_SYNTHESIS_RATE - 1

    assert not meta.synthesize_material("scraps_common")
    assert meta.materials["scraps_common"] == MATERIAL_SYNTHESIS_RATE - 1
    assert "scraps_rare" not in meta.materials


def test_synthesis_exact_balance_zeroes_lower_tier(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_common"] = MATERIAL_SYNTHESIS_RATE

    assert meta.synthesize_material("scraps_common")

    assert meta.materials["scraps_common"] == 0
    assert meta.materials["scraps_rare"] == 1


def test_synthesis_batch_over_balance_fails_unchanged(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_rare"] = 9

    # 2 обмена = 10 тряпок, а есть только 9
    assert not meta.synthesize_material("scraps_rare", times=2)
    assert meta.materials["scraps_rare"] == 9


def test_synthesis_top_tier_not_convertible(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_legendary"] = 100

    assert not meta.synthesize_material("scraps_legendary")
    assert meta.materials["scraps_legendary"] == 100


def test_synthesis_unknown_material_fails(tmp_path):
    meta = make_meta(tmp_path)
    assert not meta.synthesize_material("not_a_material")


def test_synthesis_non_positive_times_fails(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_common"] = 100

    assert not meta.synthesize_material("scraps_common", times=0)
    assert meta.materials["scraps_common"] == 100


def test_synthesized_materials_persist(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.materials["scraps_common"] = 5
    meta.synthesize_material("scraps_common")
    meta.save()

    loaded = MetaSave(path)
    # Нулевой остаток нижних тряпок сохраняется вместе с верхними
    assert loaded.materials == {"scraps_common": 0, "scraps_rare": 1}


def test_synthesis_menu_builds_and_draws_empty(tmp_path):
    meta = make_meta(tmp_path)
    menu = MaterialSynthesisMenu(meta)

    # 3 шага цепочки x 2 кнопки + "Назад"
    assert len(menu.buttons) == 7
    menu.draw(pygame.display.get_surface())


def test_synthesis_menu_buttons_disabled_without_materials(tmp_path):
    meta = make_meta(tmp_path)
    menu = MaterialSynthesisMenu(meta)

    labels = [button.label for button in menu.buttons]
    assert "5 белых -> 1 синих" in labels
    assert all(
        button.disabled
        for button in menu.buttons
        if button.label != "Назад"
    )


def test_synthesis_menu_single_click_converts(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_common"] = 6
    menu = MaterialSynthesisMenu(meta)
    single = next(
        button
        for button in menu.buttons
        if button.label == "5 белых -> 1 синих"
    )
    batch = next(
        button for button in menu.buttons if button.label == "Всё (×1)"
    )
    assert not single.disabled
    assert not batch.disabled

    menu._synthesize("scraps_common", 1)

    assert meta.materials == {"scraps_common": 1, "scraps_rare": 1}
    # Кнопки пересобраны: обменять больше нечего
    assert all(
        button.disabled
        for button in menu.buttons
        if button.label != "Назад"
    )
    menu.draw(pygame.display.get_surface())


def test_synthesis_menu_batch_converts_everything(tmp_path):
    meta = make_meta(tmp_path)
    meta.materials["scraps_rare"] = 11
    menu = MaterialSynthesisMenu(meta)
    batch = next(
        button for button in menu.buttons if button.label == "Всё (×2)"
    )
    assert not batch.disabled

    menu._synthesize("scraps_rare", 2)

    assert meta.materials == {"scraps_rare": 1, "scraps_epic": 2}
    menu.draw(pygame.display.get_surface())


def test_synthesis_menu_batch_click_converts_whole_batch(tmp_path):
    """Клик по «Всё» конвертирует весь пакет, а не один обмен.

    Регрессия позднего связывания: пакетные кнопки делили переменную
    batch последней итерации цикла и конвертировали один обмен.
    """
    meta = make_meta(tmp_path)
    meta.materials["scraps_common"] = 103
    menu = MaterialSynthesisMenu(meta)
    batch = next(
        button for button in menu.buttons if button.label == "Всё (×20)"
    )

    batch.on_click()

    assert meta.materials == {"scraps_common": 3, "scraps_rare": 20}


def test_salvage_menu_has_synthesis_entry(tmp_path):
    meta = make_meta(tmp_path)
    menu = SalvageMenu(meta)

    # Кнопка входа в синтез ведёт в подменю синтеза
    entry = next(
        button
        for button in menu.buttons
        if button.label == "Синтез тряпок"
    )
    assert not entry.disabled
