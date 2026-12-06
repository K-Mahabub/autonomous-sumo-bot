"""Sumobot simulator entry point.

Examples:
    python main.py --opponent stationary
    python main.py --opponent chaser --seed 7
    python main.py --opponent stationary --headless
    python main.py --opponent stationary --our-pos 30,0 --our-heading 90
"""

import argparse
import math
import random
import sys

from arena import Arena
from bot import Bot, COLLISION_RADIUS_CM
from controller import OurBotController, TICK_MS
from opponent import ChaserOpponent, StationaryOpponent
import physics
from sensors import SensorReadings, read_sensors


DT = TICK_MS / 1000.0  # seconds per tick
FPS = round(1000 / TICK_MS)
MAX_MATCH_TICKS = 60 * FPS  # 60 second cap

ROTATE_STEP_RAD = math.radians(5)


def parse_pos(s: str) -> tuple[float, float]:
    x, y = s.split(",")
    return float(x), float(y)


def make_opponent(name: str):
    if name == "stationary":
        return StationaryOpponent()
    if name == "chaser":
        return ChaserOpponent()
    raise ValueError(f"unknown opponent: {name}")


def init_match(args, rng: random.Random) -> tuple[Bot, Bot]:
    if args.our_pos:
        ox, oy = parse_pos(args.our_pos)
    else:
        ox, oy = -18.0, 0.0
    if args.opp_pos:
        px, py = parse_pos(args.opp_pos)
    else:
        px, py = 18.0, 0.0

    our_heading = math.radians(args.our_heading) if args.our_heading is not None \
        else math.atan2(py - oy, px - ox)
    opp_heading = math.radians(args.opp_heading) if args.opp_heading is not None \
        else math.atan2(oy - py, ox - px)

    if args.randomize_start:
        # Place both bots on a diameter through center, random angle.
        theta = rng.uniform(0, 2 * math.pi)
        r = 18.0
        ox, oy = -r * math.cos(theta), -r * math.sin(theta)
        px, py = r * math.cos(theta), r * math.sin(theta)
        our_heading = math.atan2(py - oy, px - ox)
        opp_heading = math.atan2(oy - py, ox - px)

    our_bot = Bot(x=ox, y=oy, heading=our_heading, name="OUR")
    opp_bot = Bot(x=px, y=py, heading=opp_heading, name="OPP")
    return our_bot, opp_bot


def _bot_under_point(wx: float, wy: float, *bots: Bot) -> Bot | None:
    best: Bot | None = None
    best_d2 = (COLLISION_RADIUS_CM + 2.0) ** 2
    for b in bots:
        d2 = (wx - b.x) ** 2 + (wy - b.y) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best = b
    return best


def _clamp_in_arena(bot: Bot, arena: Arena) -> None:
    max_r = arena.inner_radius - 2.0
    r = math.hypot(bot.x, bot.y)
    if r > max_r:
        bot.x = bot.x * max_r / r
        bot.y = bot.y * max_r / r


def setup_match(our_bot: Bot, opp_bot: Bot, arena: Arena, renderer) -> str:
    """Interactive setup. Returns 'START' or 'QUIT'."""
    import pygame
    dragging: Bot | None = None
    drag_offset = (0.0, 0.0)
    while True:
        mouse_pos = pygame.mouse.get_pos()
        wx, wy = renderer.s2w(*mouse_pos)
        hover = _bot_under_point(wx, wy, our_bot, opp_bot) if dragging is None \
            else dragging

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "QUIT"
            if event.type == pygame.VIDEORESIZE:
                renderer.handle_resize(event.w, event.h)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "QUIT"
                if event.key == pygame.K_F11:
                    renderer.toggle_fullscreen()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    return "START"
                elif event.key == pygame.K_a:
                    our_bot.heading += ROTATE_STEP_RAD
                elif event.key == pygame.K_d:
                    our_bot.heading -= ROTATE_STEP_RAD
                elif event.key == pygame.K_q:
                    opp_bot.heading += ROTATE_STEP_RAD
                elif event.key == pygame.K_e:
                    opp_bot.heading -= ROTATE_STEP_RAD
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    if renderer.start_button_rect().collidepoint(event.pos):
                        return "START"
                    mwx, mwy = renderer.s2w(*event.pos)
                    target = _bot_under_point(mwx, mwy, our_bot, opp_bot)
                    if target is not None:
                        dragging = target
                        drag_offset = (target.x - mwx, target.y - mwy)
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    dragging = None
            elif event.type == pygame.MOUSEMOTION and dragging is not None:
                mwx, mwy = renderer.s2w(*event.pos)
                dragging.x = mwx + drag_offset[0]
                dragging.y = mwy + drag_offset[1]
                _clamp_in_arena(dragging, arena)
            elif event.type == pygame.MOUSEWHEEL:
                mwx, mwy = renderer.s2w(*mouse_pos)
                target = _bot_under_point(mwx, mwy, our_bot, opp_bot)
                if target is not None:
                    target.heading += ROTATE_STEP_RAD * event.y

        renderer.draw_setup(our_bot, opp_bot, hover_bot=hover)
        renderer.tick(FPS)


def run_one_match(args, our_bot: Bot, opp_bot: Bot, renderer=None) -> str:
    arena = Arena()
    our_ctrl = OurBotController()
    opp_ctrl = make_opponent(args.opponent)

    our_sensors = SensorReadings()
    opp_sensors = SensorReadings()

    tick = 0
    paused = False
    winner_msg: str | None = None

    while tick < MAX_MATCH_TICKS:
        if renderer is not None:
            import pygame
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "QUIT"
                if event.type == pygame.VIDEORESIZE:
                    renderer.handle_resize(event.w, event.h)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "QUIT"
                    if event.key == pygame.K_SPACE:
                        paused = not paused
                    if event.key == pygame.K_r:
                        return "RESET"
                    if event.key == pygame.K_F11:
                        renderer.toggle_fullscreen()

        if not paused and winner_msg is None:
            # Read sensors (round-robin for ours, full for opponent).
            our_sensors = read_sensors(our_bot, opp_bot, arena,
                                       our_ctrl.ping_index, our_sensors)
            opp_sensors = read_sensors(opp_bot, our_bot, arena,
                                       opp_ctrl.ping_index, opp_sensors)

            our_left, our_right = our_ctrl.step(our_sensors)
            opp_left, opp_right = opp_ctrl.step(opp_sensors)

            physics.apply_motors(our_bot, our_left, our_right, DT)
            physics.apply_motors(opp_bot, opp_left, opp_right, DT)
            physics.resolve_collision(our_bot, opp_bot)

            our_out = arena.is_bot_out(our_bot.x, our_bot.y)
            opp_out = arena.is_bot_out(opp_bot.x, opp_bot.y)
            if our_out and opp_out:
                winner_msg = "DRAW (both out)"
            elif our_out:
                winner_msg = "OPPONENT WINS"
            elif opp_out:
                winner_msg = "OUR BOT WINS"

            tick += 1

        if renderer is not None:
            renderer.draw(our_bot, opp_bot, our_sensors, opp_sensors,
                          our_ctrl.state, tick, winner_msg, paused)
            renderer.tick(FPS)
            if winner_msg is not None:
                import time
                time.sleep(1.5)
                return winner_msg
        else:
            if winner_msg is not None:
                return winner_msg

    return winner_msg or "TIMEOUT (no winner in 60s)"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--opponent", choices=["stationary", "chaser"],
                    default="stationary")
    ap.add_argument("--headless", action="store_true",
                    help="run without pygame window")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--our-pos", type=str, default=None,
                    help="x,y in cm")
    ap.add_argument("--opp-pos", type=str, default=None,
                    help="x,y in cm")
    ap.add_argument("--our-heading", type=float, default=None,
                    help="degrees, 0 = +x")
    ap.add_argument("--opp-heading", type=float, default=None,
                    help="degrees, 0 = +x")
    ap.add_argument("--randomize-start", action="store_true")
    ap.add_argument("--matches", type=int, default=1,
                    help="number of matches to run (headless tally mode)")
    ap.add_argument("--no-setup", action="store_true",
                    help="skip the interactive setup screen")
    args = ap.parse_args(argv)

    rng = random.Random(args.seed)

    if args.headless:
        wins = {"OUR BOT WINS": 0, "OPPONENT WINS": 0}
        others = 0
        for i in range(args.matches):
            our_bot, opp_bot = init_match(args, rng)
            result = run_one_match(args, our_bot, opp_bot, renderer=None)
            if result in wins:
                wins[result] += 1
            else:
                others += 1
            print(f"match {i+1}: {result}")
        print(f"\nfinal: OUR {wins['OUR BOT WINS']}  "
              f"OPP {wins['OPPONENT WINS']}  other {others}")
        return 0

    from renderer import Renderer
    arena = Arena()
    renderer = Renderer(arena)
    try:
        while True:
            our_bot, opp_bot = init_match(args, rng)
            if not args.no_setup:
                setup_result = setup_match(our_bot, opp_bot, arena, renderer)
                if setup_result == "QUIT":
                    break
            result = run_one_match(args, our_bot, opp_bot, renderer=renderer)
            print(f"match: {result}")
            if result == "QUIT":
                break
            # 'RESET' or natural end falls through to setup again.
    finally:
        renderer.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
