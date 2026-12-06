"""Pygame top-down renderer. All world coords in cm; we scale to pixels."""

import math
import pygame

from arena import Arena
from bot import Bot, BOT_LENGTH_CM, BOT_WIDTH_CM, COLLISION_RADIUS_CM
from sensors import MAX_PING_DISTANCE_CM, SensorReadings, US_HALF_BEAM_RAD


WINDOW_PX = 900
MARGIN_PX = 60


class Renderer:
    def __init__(self, arena: Arena):
        pygame.init()
        pygame.display.set_caption("Sumobot Simulator")
        self.windowed_size = (WINDOW_PX, WINDOW_PX)
        self.screen = pygame.display.set_mode(self.windowed_size,
                                              pygame.RESIZABLE)
        self.fullscreen = False
        self.font = pygame.font.SysFont("monospace", 14)
        self.med_font = pygame.font.SysFont("monospace", 18, bold=True)
        self.big_font = pygame.font.SysFont("monospace", 28, bold=True)
        self.arena = arena
        self.clock = pygame.time.Clock()
        self._compute_view()

    # ---- view / window helpers -------------------------------------------

    def _compute_view(self) -> None:
        w, h = self.screen.get_size()
        self.win_w, self.win_h = w, h
        side = min(w, h)
        view_cm = self.arena.diameter_cm * 1.2
        self.scale = (side - 2 * MARGIN_PX) / view_cm
        self.cx_px = w // 2
        self.cy_px = h // 2

    def handle_resize(self, w: int, h: int) -> None:
        if self.fullscreen:
            return
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        self.windowed_size = (w, h)
        self._compute_view()

    def toggle_fullscreen(self) -> None:
        if self.fullscreen:
            self.screen = pygame.display.set_mode(self.windowed_size,
                                                  pygame.RESIZABLE)
            self.fullscreen = False
        else:
            self.windowed_size = self.screen.get_size()
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.fullscreen = True
        self._compute_view()

    def w2s(self, x: float, y: float) -> tuple[int, int]:
        # World +y is up; screen +y is down.
        return (int(self.cx_px + x * self.scale),
                int(self.cy_px - y * self.scale))

    def s2w(self, px: float, py: float) -> tuple[float, float]:
        x = (px - self.cx_px) / self.scale
        y = (self.cy_px - py) / self.scale
        return x, y

    def cm2px(self, d: float) -> int:
        return max(1, int(d * self.scale))

    def start_button_rect(self) -> pygame.Rect:
        w, h = 220, 56
        return pygame.Rect(self.win_w // 2 - w // 2,
                           self.win_h - h - 24, w, h)

    # ---- match-time draw -------------------------------------------------

    def draw(self, our_bot: Bot, opp_bot: Bot,
             our_sensors: SensorReadings, opp_sensors: SensorReadings,
             our_state: str, tick: int, winner: str | None = None,
             paused: bool = False) -> None:
        self._compute_view()
        self.screen.fill((30, 30, 35))
        self._draw_arena()
        self._draw_bot(opp_bot, (180, 80, 80), opp_sensors, label="OPP",
                       draw_cones=True)
        self._draw_bot(our_bot, (80, 160, 220), our_sensors, label="OUR",
                       draw_cones=True)
        self._draw_hud(our_bot, our_sensors, our_state, tick)
        if paused:
            self._draw_center_text("PAUSED  (space to resume)", (255, 230, 100))
        elif winner is not None:
            self._draw_center_text(winner, (255, 230, 100))
        pygame.display.flip()

    # ---- setup-time draw -------------------------------------------------

    def draw_setup(self, our_bot: Bot, opp_bot: Bot,
                   hover_bot: Bot | None = None) -> None:
        self._compute_view()
        self.screen.fill((30, 30, 35))
        self._draw_arena()
        empty = SensorReadings()
        self._draw_bot(opp_bot, (180, 80, 80), empty, label="OPP",
                       draw_cones=False,
                       highlight=(hover_bot is opp_bot))
        self._draw_bot(our_bot, (80, 160, 220), empty, label="OUR",
                       draw_cones=False,
                       highlight=(hover_bot is our_bot))
        self._draw_setup_hud(our_bot, opp_bot)
        self._draw_start_button()
        pygame.display.flip()

    def _draw_setup_hud(self, our_bot: Bot, opp_bot: Bot) -> None:
        lines = [
            "SETUP - place the bots, then press START",
            "",
            "[click + drag]   move a bot",
            "[mouse wheel]    rotate bot under cursor",
            "[A] / [D]        rotate OUR bot",
            "[Q] / [E]        rotate OPP bot",
            "[Enter]          start match",
            "[F11]            toggle fullscreen",
            "[esc]            quit",
            "",
            f"OUR  x={our_bot.x:+6.1f}  y={our_bot.y:+6.1f}"
            f"  hdg={math.degrees(our_bot.heading) % 360:6.1f}",
            f"OPP  x={opp_bot.x:+6.1f}  y={opp_bot.y:+6.1f}"
            f"  hdg={math.degrees(opp_bot.heading) % 360:6.1f}",
        ]
        y = 10
        for ln in lines:
            surf = self.font.render(ln, True, (220, 220, 220))
            self.screen.blit(surf, (10, y))
            y += 16

    def _draw_start_button(self) -> bool:
        rect = self.start_button_rect()
        mx, my = pygame.mouse.get_pos()
        hovered = rect.collidepoint(mx, my)
        bg = (90, 200, 110) if hovered else (60, 160, 80)
        pygame.draw.rect(self.screen, bg, rect, border_radius=10)
        pygame.draw.rect(self.screen, (240, 240, 240), rect, 2,
                         border_radius=10)
        txt = self.med_font.render("START", True, (15, 15, 15))
        self.screen.blit(txt, txt.get_rect(center=rect.center))
        return hovered

    # ---- shared primitives -----------------------------------------------

    def _draw_arena(self) -> None:
        center = self.w2s(0, 0)
        outer = self.cm2px(self.arena.outer_radius)
        inner = self.cm2px(self.arena.inner_radius)
        pygame.draw.circle(self.screen, (240, 240, 240), center, outer)
        pygame.draw.circle(self.screen, (15, 15, 15), center, inner)

    def _draw_bot(self, bot: Bot, color: tuple[int, int, int],
                  sensors: SensorReadings, label: str,
                  draw_cones: bool, highlight: bool = False) -> None:
        hl = BOT_LENGTH_CM / 2
        hw = BOT_WIDTH_CM / 2
        corners_body = [(hl, hw), (hl, -hw), (-hl, -hw), (-hl, hw)]
        pts = [self.w2s(*bot.body_to_world(cx, cy)) for cx, cy in corners_body]
        pygame.draw.polygon(self.screen, color, pts)
        wedge_body = [(hl, hw), (hl + 3, 0), (hl, -hw)]
        wedge_pts = [self.w2s(*bot.body_to_world(cx, cy))
                     for cx, cy in wedge_body]
        pygame.draw.polygon(self.screen, (220, 220, 220), wedge_pts)

        ring_color = (255, 235, 120) if highlight else (90, 90, 90)
        ring_width = 2 if highlight else 1
        pygame.draw.circle(self.screen, ring_color, self.w2s(bot.x, bot.y),
                           self.cm2px(COLLISION_RADIUS_CM), ring_width)

        for i, (ex, ey) in enumerate(bot.edge_sensor_positions()):
            triggered = (sensors.edge_left if i == 0 else sensors.edge_right)
            c = (255, 60, 60) if triggered else (50, 200, 50)
            pygame.draw.circle(self.screen, c, self.w2s(ex, ey), 4)

        if draw_cones:
            dists = (sensors.us_left, sensors.us_center, sensors.us_right)
            for (ox, oy, oh), d in zip(bot.ultrasonic_origins(), dists):
                hit = d > 0
                length = d if hit else MAX_PING_DISTANCE_CM
                cone_color = (255, 200, 60) if hit else (110, 110, 130)
                left = (ox + math.cos(oh + US_HALF_BEAM_RAD) * length,
                        oy + math.sin(oh + US_HALF_BEAM_RAD) * length)
                right = (ox + math.cos(oh - US_HALF_BEAM_RAD) * length,
                         oy + math.sin(oh - US_HALF_BEAM_RAD) * length)
                pts = [self.w2s(ox, oy), self.w2s(*left), self.w2s(*right)]
                surf = pygame.Surface((self.win_w, self.win_h),
                                      pygame.SRCALPHA)
                pygame.draw.polygon(surf, (*cone_color, 60), pts)
                self.screen.blit(surf, (0, 0))

        lx, ly = self.w2s(bot.x, bot.y + BOT_LENGTH_CM / 2 + 3)
        text = self.font.render(label, True, color)
        self.screen.blit(text, (lx - text.get_width() // 2, ly - 16))

    def _draw_hud(self, bot: Bot, sensors: SensorReadings,
                  state: str, tick: int) -> None:
        lines = [
            f"tick    {tick:6d}    state {state}",
            f"motors  L={bot.left_pwm:+4d}  R={bot.right_pwm:+4d}",
            f"pose    x={bot.x:+6.1f}  y={bot.y:+6.1f}"
            f"  hdg={math.degrees(bot.heading):+6.1f}",
            f"us      L={sensors.us_left:3d}  C={sensors.us_center:3d}"
            f"  R={sensors.us_right:3d}",
            f"edge    L={'X' if sensors.edge_left else '.'}"
            f"    R={'X' if sensors.edge_right else '.'}",
            "",
            "[space] pause   [r] setup   [F11] fullscreen   [esc] quit",
        ]
        y = 10
        for ln in lines:
            surf = self.font.render(ln, True, (220, 220, 220))
            self.screen.blit(surf, (10, y))
            y += 16

    def _draw_center_text(self, msg: str, color) -> None:
        surf = self.big_font.render(msg, True, color)
        rect = surf.get_rect(center=(self.win_w // 2, self.win_h // 2))
        bg = pygame.Surface((rect.width + 30, rect.height + 16),
                            pygame.SRCALPHA)
        bg.fill((0, 0, 0, 180))
        self.screen.blit(bg, (rect.x - 15, rect.y - 8))
        self.screen.blit(surf, rect)

    def tick(self, fps: int) -> None:
        self.clock.tick(fps)

    def shutdown(self) -> None:
        pygame.quit()
