"""Opponent controllers, same interface as OurBotController."""

from controller import (
    ATTACK_DISTANCE_CM,
    EDGE_REVERSE_TIME_MS,
    EDGE_TURN_TIME_MS,
    SPEED_ATTACK,
    SPEED_NORMAL,
    SPEED_REVERSE,
    _ms_to_ticks,
    _dist_or_inf,
)
from sensors import SensorReadings


class StationaryOpponent:
    LABEL = "OPP"
    state = "IDLE"
    ping_index = None  # opponent reads all sensors per tick (simpler)

    def step(self, sensors: SensorReadings) -> tuple[int, int]:
        return 0, 0


class ChaserOpponent:
    """Simple: avoid edges, then charge anything in front."""

    LABEL = "OPP"

    def __init__(self):
        self._pending: list[list[int]] = []
        self._state = "INIT"

    @property
    def state(self) -> str:
        return self._state

    ping_index = None  # update all 3 US per tick

    def step(self, sensors: SensorReadings) -> tuple[int, int]:
        if self._pending:
            head = self._pending[0]
            head[2] -= 1
            if head[2] <= 0:
                self._pending.pop(0)
            return head[0], head[1]

        if sensors.edge_left and sensors.edge_right:
            self._state = "EDGE_BOTH"
            self._queue_reverse_then_spin(spin_ticks=_ms_to_ticks(700),
                                          spin_right=True)
            return self._consume_pending()
        if sensors.edge_left:
            self._state = "EDGE_LEFT"
            self._queue_reverse_then_spin(spin_ticks=_ms_to_ticks(EDGE_TURN_TIME_MS),
                                          spin_right=True)
            return self._consume_pending()
        if sensors.edge_right:
            self._state = "EDGE_RIGHT"
            self._queue_reverse_then_spin(spin_ticks=_ms_to_ticks(EDGE_TURN_TIME_MS),
                                          spin_right=False)
            return self._consume_pending()

        d_l = _dist_or_inf(sensors.us_left)
        d_c = _dist_or_inf(sensors.us_center)
        d_r = _dist_or_inf(sensors.us_right)
        nearest = min(d_l, d_c, d_r)

        if nearest <= ATTACK_DISTANCE_CM:
            if nearest == d_c:
                self._state = "ATTACK"
                return SPEED_ATTACK, SPEED_ATTACK
            if nearest == d_l:
                self._state = "TURN_LEFT"
                return -SPEED_NORMAL // 2, SPEED_NORMAL // 2
            self._state = "TURN_RIGHT"
            return SPEED_NORMAL // 2, -SPEED_NORMAL // 2

        # No opponent seen: spin counter-clockwise to differ from our bot.
        self._state = "SEARCH"
        return -120, 120

    def _queue_reverse_then_spin(self, spin_ticks: int, spin_right: bool) -> None:
        rev_ticks = _ms_to_ticks(EDGE_REVERSE_TIME_MS)
        self._pending.append([-SPEED_REVERSE, -SPEED_REVERSE, rev_ticks])
        if spin_right:
            self._pending.append([SPEED_NORMAL, -SPEED_NORMAL, spin_ticks])
        else:
            self._pending.append([-SPEED_NORMAL, SPEED_NORMAL, spin_ticks])

    def _consume_pending(self) -> tuple[int, int]:
        head = self._pending[0]
        head[2] -= 1
        if head[2] <= 0:
            self._pending.pop(0)
        return head[0], head[1]
