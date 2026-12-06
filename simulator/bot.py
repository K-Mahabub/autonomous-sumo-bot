"""Bot pose, geometry, and motor state. All units in cm / radians."""

import math
from dataclasses import dataclass, field


# Geometry from SumoBot_Complete_Guide.md §5 (15 x 20 cm footprint).
BOT_LENGTH_CM = 20.0   # along heading axis
BOT_WIDTH_CM = 15.0    # perpendicular to heading
WHEELBASE_CM = 13.0    # distance between left and right wheels

# Half-diagonal of the 15x20 rectangle is ~12.5 cm; use slightly less so two
# bots can sit beside each other without instantly overlapping.
COLLISION_RADIUS_CM = 9.0

# Ultrasonic sensor mount positions (relative to bot center, +x = forward).
# Three sensors at the front edge in a fan.
US_OFFSETS = [
    # (forward_cm, lateral_cm, angle_offset_rad)  lateral +y = left, -y = right
    (BOT_LENGTH_CM / 2 - 0.5,  3.0,  math.radians(25)),   # left
    (BOT_LENGTH_CM / 2 - 0.5,  0.0,  0.0),                # center
    (BOT_LENGTH_CM / 2 - 0.5, -3.0, -math.radians(25)),   # right
]

# Edge sensor positions: front-left and front-right corners, looking down.
EDGE_OFFSETS = [
    (BOT_LENGTH_CM / 2 - 1.0,  BOT_WIDTH_CM / 2 - 1.0),   # left
    (BOT_LENGTH_CM / 2 - 1.0, -(BOT_WIDTH_CM / 2 - 1.0)), # right
]


@dataclass
class Bot:
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0       # radians, 0 = +x axis
    left_pwm: int = 0          # -255..255
    right_pwm: int = 0
    name: str = "bot"

    def body_to_world(self, fx: float, fy: float) -> tuple[float, float]:
        c, s = math.cos(self.heading), math.sin(self.heading)
        wx = self.x + fx * c - fy * s
        wy = self.y + fx * s + fy * c
        return wx, wy

    def edge_sensor_positions(self) -> list[tuple[float, float]]:
        return [self.body_to_world(fx, fy) for fx, fy in EDGE_OFFSETS]

    def ultrasonic_origins(self) -> list[tuple[float, float, float]]:
        """Returns (world_x, world_y, world_heading) for each US sensor."""
        out = []
        for fx, fy, angle_off in US_OFFSETS:
            wx, wy = self.body_to_world(fx, fy)
            out.append((wx, wy, self.heading + angle_off))
        return out
