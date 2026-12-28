from dataclasses import dataclass
import random

from meta.equipment import EQUIPMENT_SLOTS
from settings.items import (
    AFFIX_POOLS,
    AFFIX_RANGES,
    AFFIX_STAT_NAMES,
    ITEM_RARITIES,
    ITEM_RARITY_IDS,
    STAT_ORDER,
)
from settings.legendary_powers import (
    LEGENDARY_POWER_CHANCE,
    LEGENDARY_POWER_IDS,
    LEGENDARY_POWER_POOLS,
    LEGENDARY_POWERS,
)


# Глобальный счётчик uid предметов (уникальны в рамках сессии и сейва)
_uid_next = 1


def seed_uid_counter(min_next_uid: int) -> None:
    """Продвинуть счётчик uid за сохранённые предметы.

    Вызывается после загрузки сейва: новые предметы не пересекаются
    по uid с предметами из прошлого сеанса.
    """
    global _uid_next
    _uid_next = max(_uid_next, min_next_uid)


@dataclass(frozen=True)
class ItemAffix:
    """Аффикс предмета: бонус к одному стату"""

    stat_id: str
    value: float


@dataclass(frozen=True)
class Item:
    """Предмет экипировки с аффиксами

    enchanted - стат зачарованного аффикса (D3-реролл): после первого
    реролла меняется только он, прочие аффиксы заперты навсегда.
    legendary_power - легендарный эффект (только оранжевые, без ролла
    значения, привязан к слоту предмета).
    """

    uid: int
    slot_id: str
    rarity: str
    affixes: tuple[ItemAffix, ...]
    enchanted: str | None = None
    legendary_power: str | None = None


def _roll_value(stat_id: str, rarity: str) -> float:
    """Ролл значения аффикса в диапазоне стата для редкости.

    Статы в очках (диапазон от 1 и выше) округляются до целого,
    дробные проценты - до 3 знаков.
    """
    low, high = AFFIX_RANGES[stat_id][rarity]
    value = random.uniform(low, high)
    if low >= 1 and high >= 1:
        return float(round(value))
    return round(value, 3)


def _roll_legendary_power(slot_id: str, rarity: str) -> str | None:
    """Ролл легендарного эффекта для предмета.

    Только у оранжевых и с шансом LEGENDARY_POWER_CHANCE; эффект
    выбирается из пула слота (LEGENDARY_POWER_POOLS).
    """
    if rarity != "orange":
        return None
    if random.random() >= LEGENDARY_POWER_CHANCE:
        return None
    pool = LEGENDARY_POWER_POOLS.get(slot_id)
    if not pool:
        return None
    return random.choice(pool)


def roll_item(slot_id: str, rarity: str, uid: int | None = None) -> Item:
    """Создать предмет: уникальные статы из пула слота, значения по редкости.

    Дубликатов статов нет: если в пуле слота статов меньше, чем аффиксов
    у редкости, у предмета будет меньше аффиксов (пулы расширятся позже).
    Оранжевый предмет может качнуть легендарный эффект своего слота.
    """
    pool = AFFIX_POOLS.get(slot_id)
    if pool is None:
        raise KeyError(f"Неизвестный слот предмета: {slot_id}")
    rarity_data = next((r for r in ITEM_RARITIES if r.id == rarity), None)
    if rarity_data is None:
        raise KeyError(f"Неизвестная редкость предмета: {rarity}")
    if uid is None:
        global _uid_next
        uid = _uid_next
        _uid_next += 1
    stat_ids = random.sample(pool, min(rarity_data.affix_count, len(pool)))
    affixes = tuple(
        ItemAffix(stat_id=stat_id, value=_roll_value(stat_id, rarity))
        for stat_id in stat_ids
    )
    return Item(
        uid=uid,
        slot_id=slot_id,
        rarity=rarity,
        affixes=affixes,
        legendary_power=_roll_legendary_power(slot_id, rarity),
    )


def roll_single_affix(
    slot_id: str, rarity: str, exclude: tuple[str, ...] = ()
) -> ItemAffix:
    """Ролл одного аффикса: стат из пула слота вне exclude, значение по редкости.

    Дубликатов статов нет: исключая статы уже имеющихся аффиксов
    предмета, новый аффикс не совпадёт ни с одним из них.
    """
    pool = [
        stat_id
        for stat_id in AFFIX_POOLS.get(slot_id, [])
        if stat_id not in exclude
    ]
    if not pool:
        raise KeyError(f"В пуле слота {slot_id} нет статов вне {exclude}")
    stat_id = random.choice(pool)
    return ItemAffix(stat_id=stat_id, value=_roll_value(stat_id, rarity))


def sorted_affixes(item: Item) -> tuple[ItemAffix, ...]:
    """Аффиксы предмета в порядке важности статов (STAT_ORDER) для UI"""
    return tuple(
        sorted(item.affixes, key=lambda affix: STAT_ORDER.index(affix.stat_id))
    )


def item_to_dict(item: Item) -> dict:
    """Сериализация предмета для JSON-сейва"""
    return {
        "uid": item.uid,
        "slot_id": item.slot_id,
        "rarity": item.rarity,
        "enchanted": item.enchanted,
        "legendary_power": item.legendary_power,
        "affixes": [
            {"stat_id": affix.stat_id, "value": affix.value}
            for affix in item.affixes
        ],
    }


def item_from_dict(data: dict) -> Item:
    """Восстановление предмета из JSON с валидацией по настройкам"""
    slot_id = data["slot_id"]
    if slot_id not in AFFIX_POOLS:
        raise KeyError(f"Неизвестный слот предмета: {slot_id}")
    rarity = data["rarity"]
    if rarity not in ITEM_RARITY_IDS:
        raise KeyError(f"Неизвестная редкость предмета: {rarity}")
    affixes = []
    for affix_data in data["affixes"]:
        stat_id = affix_data["stat_id"]
        # Стат проверяем глобально, а не по текущему пулу слота: пулы
        # правились, старые сохранённые предметы должны грузиться
        if stat_id not in AFFIX_STAT_NAMES:
            raise KeyError(f"Неизвестный стат аффикса: {stat_id}")
        affixes.append(ItemAffix(stat_id=stat_id, value=affix_data["value"]))
    # enchanted опционален: предметы старых сейвов без реролла грузятся
    enchanted = data.get("enchanted")
    if enchanted is not None and enchanted not in (
        affix.stat_id for affix in affixes
    ):
        raise KeyError(f"Зачарованный стат {enchanted} не у предмета")
    # legendary_power опционален: старые сейвы без легендарок грузятся
    legendary_power = data.get("legendary_power")
    if legendary_power is not None:
        if legendary_power not in LEGENDARY_POWER_IDS:
            raise KeyError(
                f"Неизвестный легендарный эффект: {legendary_power}"
            )
        if LEGENDARY_POWERS[legendary_power].slot_id != slot_id:
            raise KeyError(
                f"Легендарка {legendary_power} не качается на слоте {slot_id}"
            )
    return Item(
        uid=data["uid"],
        slot_id=slot_id,
        rarity=rarity,
        affixes=tuple(affixes),
        enchanted=enchanted,
        legendary_power=legendary_power,
    )


def item_base_name(item: Item) -> str:
    """Имя предмета без суффикса легендарки (для компактных кубиков)"""
    for slot in EQUIPMENT_SLOTS:
        if slot.id == item.slot_id:
            return slot.name
    return item.slot_id


def item_display_name(item: Item) -> str:
    """Имя предмета для UI: имя слота; легендарка добавляет [эффект]"""
    name = item_base_name(item)
    if item.legendary_power:
        name += f" [{LEGENDARY_POWERS[item.legendary_power].name}]"
    return name


def apply_legendary_powers(meta_save, game):
    """Применить легендарные свойства надетых предметов героя к забегу.

    Собирает id легендарок в player.legendary_powers - условные
    эффекты читают этот сет в хуках Player. Статические модификаторы
    (Стеклянная пушка и др.) применяются здесь же при старте рана.
    """
    character_id = game.character.id
    powers = {
        item.legendary_power
        for item in meta_save.item_equipped.get(character_id, {}).values()
        if item.legendary_power
    }
    game.player.legendary_powers = powers


def apply_item_affixes(meta_save, game):
    """Применить аффиксы надетых предметов героя к забегу при старте"""
    player = game.player
    character_id = game.character.id
    for item in meta_save.item_equipped.get(character_id, {}).values():
        for affix in item.affixes:
            value = affix.value
            if affix.stat_id == "max_health":
                bonus = int(value)
                player.max_health += bonus
                player.health += bonus
            elif affix.stat_id == "crit_chance":
                player.critical_chance += value
            elif affix.stat_id == "base_damage":
                player.base_damage += int(value)
            elif affix.stat_id == "attack_size":
                # Размер атак - множитель: прибавляем к 1.0 базе
                player.increase_weapon_size(1 + value)
            elif affix.stat_id == "crit_damage":
                player.critical_damage += value
            elif affix.stat_id == "speed":
                player.speed += value
            elif affix.stat_id == "cooldown":
                # Хранится положительным: множитель кулдаунов снижается
                player.cooldown_multiplier += -value
            elif affix.stat_id == "hp_regen":
                # Регенерация HP за тик (раз в 5 секунд)
                player.hp_regen += int(value)
            elif affix.stat_id == "vampire":
                # Вампиризм: лечение за каждого поражённого врага
                player.vampire += int(value)
            elif affix.stat_id == "magnet":
                player.magnet_radius += int(value)
            elif affix.stat_id == "exp_gain":
                # Бонус опыта: прибавка к множителю exp_boost
                player.exp_boost += value
            elif affix.stat_id == "coin_luck":
                # Шанс монет с обычного моба
                game.loot_manager.drop_chances["coin"] += value
