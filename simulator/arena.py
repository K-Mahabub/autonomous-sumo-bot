"""Sumo ring geometry. All measurements in centimeters."""

from dataclasses import dataclass


@dataclass
class Arena:
    diameter_cm: float = 75.0
    border_width_cm: float = 2.5

    @property
    def outer_radius(self) -> float:
        return self.diameter_cm / 2.0

    @property
    def inner_radius(self) -> float:
        return self.outer_radius - self.border_width_cm

    def point_on_white(self, x: float, y: float) -> bool:
        r = (x * x + y * y) ** 0.5
        return self.inner_radius <= r <= self.outer_radius

    def is_bot_out(self, x: float, y: float) -> bool:
        # A bot is out when its center crosses the inner radius (white border).
        r = (x * x + y * y) ** 0.5
        return r > self.inner_radius
