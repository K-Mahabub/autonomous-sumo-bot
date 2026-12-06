"""Differential-drive kinematics + hard-circle collision (no inertia)."""

import math

from bot import Bot, WHEELBASE_CM, COLLISION_RADIUS_CM


# Tune: N20 with 45 mm wheel at ~220 RPM => pi * 0.045 m * 220 / 60 = ~0.52 m/s.
MAX_WHEEL_SPEED_CM_S = 50.0


def pwm_to_cm_per_s(pwm: int) -> float:
    return (pwm / 255.0) * MAX_WHEEL_SPEED_CM_S


def apply_motors(bot: Bot, left_pwm: int, right_pwm: int, dt: float) -> None:
    bot.left_pwm = max(-255, min(255, int(left_pwm)))
    bot.right_pwm = max(-255, min(255, int(right_pwm)))

    v_l = pwm_to_cm_per_s(bot.left_pwm)
    v_r = pwm_to_cm_per_s(bot.right_pwm)

    v = (v_l + v_r) / 2.0
    omega = (v_r - v_l) / WHEELBASE_CM

    bot.x += v * math.cos(bot.heading) * dt
    bot.y += v * math.sin(bot.heading) * dt
    bot.heading += omega * dt
    # Wrap heading into [-pi, pi] just to keep numbers tidy.
    bot.heading = math.atan2(math.sin(bot.heading), math.cos(bot.heading))


def resolve_collision(a: Bot, b: Bot) -> None:
    """Hard circle-circle collision. Push along the contact normal.

    The bot driving 'into' the contact gets to keep its position; the other
    bot is shoved. If neither is moving toward the contact, the overlap is
    split evenly. No mass or inertia - this is just enough physics so that a
    ramming bot actually pushes its opponent.
    """
    dx = b.x - a.x
    dy = b.y - a.y
    dist = math.hypot(dx, dy)
    min_dist = 2 * COLLISION_RADIUS_CM
    if dist >= min_dist:
        return

    if dist < 1e-6:
        # Degenerate: same position. Push apart along a's heading.
        nx, ny = math.cos(a.heading), math.sin(a.heading)
        dist = 0.0
    else:
        nx, ny = dx / dist, dy / dist

    overlap = min_dist - dist

    # Project each bot's forward velocity onto the contact normal.
    # Positive = pushing into the other bot.
    a_v = (a.left_pwm + a.right_pwm) / 2.0 / 255.0 * MAX_WHEEL_SPEED_CM_S
    b_v = (b.left_pwm + b.right_pwm) / 2.0 / 255.0 * MAX_WHEEL_SPEED_CM_S
    a_push = a_v * (math.cos(a.heading) * nx + math.sin(a.heading) * ny)
    b_push = b_v * (math.cos(b.heading) * (-nx) + math.sin(b.heading) * (-ny))

    if a_push > b_push:
        # A is the aggressor; shove B along normal.
        b.x += nx * overlap
        b.y += ny * overlap
    elif b_push > a_push:
        a.x -= nx * overlap
        a.y -= ny * overlap
    else:
        a.x -= nx * overlap * 0.5
        a.y -= ny * overlap * 0.5
        b.x += nx * overlap * 0.5
        b.y += ny * overlap * 0.5
