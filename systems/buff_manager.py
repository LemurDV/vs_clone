from dataclasses import dataclass

from settings.power_orbs import PowerOrb


@dataclass
class ActiveBuff:
    """Активный бафф сферы силы: тип и окно действия.

    Время считается от game.game_time (замороженного на паузе меню
    улучшений), поэтому пауза не тратит длительность баффа.
    """

    orb: PowerOrb
    end_time: int  # мс от начала рана

    def remaining_ms(self, game_time: int) -> int:
        """Сколько осталось до истечения (0 - уже истёк)"""
        return max(0, self.end_time - game_time)


class BuffManager:
    """Активные временные баффы игрока (сферы силы).

    Баффы не стакаются: повторный подбор той же сферы обновляет
    таймер, но не усиливает множитель.
    """

    def __init__(self):
        self.buffs: dict[str, ActiveBuff] = {}

    def activate(self, orb: PowerOrb, game_time: int):
        """Активировать бафф сферы; повторная активация обновляет таймер"""
        if orb.duration_ms <= 0:
            return
        self.buffs[orb.id] = ActiveBuff(
            orb=orb,
            end_time=game_time + orb.duration_ms,
        )

    def update(self, game_time: int):
        """Снять истёкшие баффы"""
        expired = [
            orb_id
            for orb_id, buff in self.buffs.items()
            if buff.end_time <= game_time
        ]
        for orb_id in expired:
            del self.buffs[orb_id]

    @property
    def active(self) -> list[ActiveBuff]:
        """Активные баффы (для HUD)"""
        return list(self.buffs.values())

    def _multiplier(self, attribute: str) -> float:
        result = 1.0
        for buff in self.buffs.values():
            result *= getattr(buff.orb, attribute)
        return result

    def damage_multiplier(self) -> float:
        return self._multiplier("damage_multiplier")

    def cooldown_multiplier(self) -> float:
        return self._multiplier("cooldown_multiplier")

    def speed_multiplier(self) -> float:
        return self._multiplier("speed_multiplier")
