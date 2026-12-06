"""Simulated HC-SR04 + TCRT5000 readings."""

import math
from dataclasses import dataclass

from arena import Arena
from bot import Bot, COLLISION_RADIUS_CM

MAX_PING_DISTANCE_CM = 80
US_HALF_BEAM_RAD = math.radians(7.5)  # 15-degree cone => 7.5 each side


@dataclass
class SensorReadings:
    # Ultrasonic distances in cm. 0 == no echo / out of range, matching NewPing.
    us_left: int = 0
    us_center: int = 0
    us_right: int = 0
    # Edge: True == sensor sees white border.
    edge_left: bool = False
    edge_right: bool = False


def _ray_vs_circle(ox: float, oy: float, dx: float, dy: float,
                   cx: float, cy: float, r: float) -> float | None:
    """Distance from (ox, oy) to circle (cx, cy, r) along unit dir (dx, dy).
    Returns None if no forward hit."""
    fx, fy = ox - cx, oy - cy
    b = fx * dx + fy * dy
    c = fx * fx + fy * fy - r * r
    disc = b * b - c
    if disc < 0:
        return None
    sq = math.sqrt(disc)
    t1 = -b - sq
    if t1 > 0:
        return t1
    t2 = -b + sq
    if t2 > 0:
        return t2
    return None


def ping_one(sensor_x: float, sensor_y: float, sensor_heading: float,
             target: Bot) -> int:
    """Cast 3 rays inside the 15-degree cone and return the closest hit (cm).

    Returns 0 if nothing within MAX_PING_DISTANCE_CM (matches NewPing.ping_cm).
    """
    best = None
    for off in (-US_HALF_BEAM_RAD, 0.0, US_HALF_BEAM_RAD):
        h = sensor_heading + off
        dx, dy = math.cos(h), math.sin(h)
        t = _ray_vs_circle(sensor_x, sensor_y, dx, dy,
                           target.x, target.y, COLLISION_RADIUS_CM)
        if t is not None and t <= MAX_PING_DISTANCE_CM:
            if best is None or t < best:
                best = t
    if best is None:
        return 0
    return max(1, int(round(best)))


def read_sensors(bot: Bot, opponent: Bot, arena: Arena,
                 ping_index: int | None,
                 prev: SensorReadings) -> SensorReadings:
    """Compute new sensor readings, updating only one ultrasonic if requested.

    ping_index: 0/1/2 for left/center/right, or None to update all (used by
    opponents that don't simulate round-robin pinging).
    """
    readings = SensorReadings(
        us_left=prev.us_left,
        us_center=prev.us_center,
        us_right=prev.us_right,
    )

    origins = bot.ultrasonic_origins()
    indices = (ping_index,) if ping_index is not None else (0, 1, 2)
    for i in indices:
        ox, oy, oh = origins[i]
        d = ping_one(ox, oy, oh, opponent)
        if i == 0:
            readings.us_left = d
        elif i == 1:
            readings.us_center = d
        else:
            readings.us_right = d

    edge_positions = bot.edge_sensor_positions()
    readings.edge_left = arena.point_on_white(*edge_positions[0])
    readings.edge_right = arena.point_on_white(*edge_positions[1])

    return readings
