"""Python port of sumo_bot.ino loop(). Constants mirror the .ino verbatim.

Tweak constants here, run sim, then copy the winning values back to
../sumo_bot.ino.
"""

from sensors import SensorReadings

# --- TUNING CONSTANTS (mirror sumo_bot.ino:368-400) ---
ATTACK_DISTANCE_CM = 40
SPEED_ATTACK = 255
SPEED_NORMAL = 200
SPEED_PIVOT = 180
SPEED_SEARCH = 130
SPEED_REVERSE = 220

EDGE_REVERSE_TIME_MS = 250
EDGE_TURN_TIME_MS = 350
EDGE_180_TIME_MS = 700

SEARCH_CLOCKWISE = True

TICK_MS = 20  # must match main.py


def _ms_to_ticks(ms: int) -> int:
    return max(1, round(ms / TICK_MS))


def _dist_or_inf(d: int) -> int:
    return 9999 if d == 0 else d


class OurBotController:
    """Stateful controller. step() called once per sim tick."""

    LABEL = "OUR"

    def __init__(self):
        # FIFO of (left_pwm, right_pwm, ticks_remaining) for blocking moves.
        self._pending: list[list[int]] = []
        self._ping_turn = 0  # 0=left, 1=center, 2=right
        self._last_state = "INIT"

    @property
    def state(self) -> str:
        return self._last_state

    @property
    def ping_index(self) -> int | None:
        """Which US sensor will be updated this tick (or None if blocked)."""
        if self._pending:
            return None
        return self._ping_turn

    def step(self, sensors: SensorReadings) -> tuple[int, int]:
        # 1) If we're mid-blocking-move, hold and decrement.
        if self._pending:
            head = self._pending[0]
            head[2] -= 1
            if head[2] <= 0:
                self._pending.pop(0)
            return head[0], head[1]

        # 2) PRIORITY 1: EDGE AVOIDANCE.
        edge_l = sensors.edge_left
        edge_r = sensors.edge_right

        if edge_l and edge_r:
            self._last_state = "EDGE_BOTH"
            self._queue_reverse_then_spin(EDGE_180_TIME_MS, spin_right=True)
            return self._consume_pending()

        if edge_l:
            self._last_state = "EDGE_LEFT"
            self._queue_reverse_then_spin(EDGE_TURN_TIME_MS, spin_right=True)
            return self._consume_pending()

        if edge_r:
            self._last_state = "EDGE_RIGHT"
            self._queue_reverse_then_spin(EDGE_TURN_TIME_MS, spin_right=False)
            return self._consume_pending()

        # 3) Round-robin ping happens implicitly: main.py reads ping_index
        # before this method and provides the freshly-updated sensors.
        self._ping_turn = (self._ping_turn + 1) % 3

        # 4) PRIORITY 2: ATTACK.
        d_l = _dist_or_inf(sensors.us_left)
        d_c = _dist_or_inf(sensors.us_center)
        d_r = _dist_or_inf(sensors.us_right)

        opp_l = d_l <= ATTACK_DISTANCE_CM
        opp_c = d_c <= ATTACK_DISTANCE_CM
        opp_r = d_r <= ATTACK_DISTANCE_CM

        if opp_l or opp_c or opp_r:
            if d_c <= d_l and d_c <= d_r and opp_c:
                self._last_state = "ATTACK_CENTER"
                return SPEED_ATTACK, SPEED_ATTACK
            if d_l <= d_r and opp_l:
                self._last_state = "ATTACK_LEFT"
                # driveTurn(SPEED_PIVOT/3, SPEED_PIVOT) -> pivot toward left
                return SPEED_PIVOT // 3, SPEED_PIVOT
            if opp_r:
                self._last_state = "ATTACK_RIGHT"
                return SPEED_PIVOT, SPEED_PIVOT // 3

        # 5) PRIORITY 3: SEARCH.
        self._last_state = "SEARCH"
        if SEARCH_CLOCKWISE:
            return SPEED_SEARCH, -SPEED_SEARCH   # spinRight
        return -SPEED_SEARCH, SPEED_SEARCH       # spinLeft

    # --- helpers ---

    def _queue_reverse_then_spin(self, spin_ms: int, spin_right: bool) -> None:
        rev_ticks = _ms_to_ticks(EDGE_REVERSE_TIME_MS)
        spin_ticks = _ms_to_ticks(spin_ms)
        # Reverse segment.
        self._pending.append([-SPEED_REVERSE, -SPEED_REVERSE, rev_ticks])
        # Spin segment.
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
