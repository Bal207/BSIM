"""
robot.py — Robot physics, rendering, and autonomous API.

Heading convention:
    0°   = North  (up on screen, positive Y direction)
    90°  = East   (right on screen, positive X direction)
    180° = South  (down on screen)
    270° = West   (left on screen)

Autonomous API (all methods BLOCK until motion finishes):
    robot.drive_for(inches, speed=None)
    robot.turn_to(heading, speed=None)
    robot.turn_for(degrees, speed=None)
    robot.wait(seconds)
    robot.stop()

Sensor API (Custom Center-Based Coordinates):
    robot.get_x()          → inches right from center (negative = left)
    robot.get_y()          → inches forward from center (negative = backward)
    robot.get_heading()    → degrees (0 = North)
    robot.set_position(x, y, heading)
"""

import pygame
import math
import threading
import time
import config


# ---------------------------------------------------------------------------
def _angle_diff(current: float, target: float) -> float:
    """Shortest signed angle from current → target  (-180 to +180)."""
    return (target - current + 180) % 360 - 180


# ---------------------------------------------------------------------------
class Robot:
    def __init__(self, cfg: dict, field):
        self.cfg   = cfg
        self.field = field

        self.width  = cfg["width"]
        self.height = cfg["height"]
        self.color  = cfg["color"]
        self.accent = cfg["accent_color"]
        self.max_speed      = cfg["max_speed"]
        self.max_turn_speed = cfg["max_turn_speed"]

        # --- Thread-safety ---
        self._lock          = threading.Lock()
        self._motion_event  = threading.Event()
        self._motion_event.set()   # start as "idle"

        # --- Motion state (guarded by _lock) ---
        self._motion_type       = None   # "drive" | "turn" | None
        self._motion_target     = 0.0
        self._motion_speed      = 0.0
        self._motion_start_x    = 0.0
        self._motion_start_y    = 0.0
        self._prev_dist         = 0.0
        self._stuck_timer       = 0.0

        # Public (read from main thread, written under lock)
        self.x       = 0.0
        self.y       = 0.0
        self.heading = 0.0
        self.speed   = 0.0
        self.turn_speed = 0.0

        # --- Trail ---
        self._trail: list[tuple[int, int]] = []
        self._trail_counter = 0

        self.reset()

    # -----------------------------------------------------------------------
    def reset(self):
        """Return robot to start position and clear motion."""
        with self._lock:
            self.x       = self.cfg["start_x"]
            self.y       = self.cfg["start_y"]
            self.heading = self.cfg["start_heading"]
            self.speed      = 0.0
            self.turn_speed = 0.0
            self._motion_type = None
            self._prev_dist   = 0.0
            self._stuck_timer = 0.0
        self._trail.clear()
        self._motion_event.set()   # unblock any waiting auton thread

    # -----------------------------------------------------------------------
    #  MAIN-THREAD METHODS
    # -----------------------------------------------------------------------

    def drive_input(self, forward: float, turn: float, dt: float):
        """Driver control — called from main thread."""
        with self._lock:
            self.speed      = forward * self.max_speed
            self.turn_speed = turn    * self.max_turn_speed

    def _is_colliding(self, test_x: float, test_y: float) -> bool:
        """Helper to check if the robot would collide at a given center-relative position."""
        # Convert custom center-relative position to standard absolute field inches
        old_x = 72.0 + test_x
        old_y = 72.0 - test_y

        sx, sy = self.field.field_to_screen(old_x, old_y)
        sw = max(4, int(self.width  * self.field.scale))
        sh = max(4, int(self.height * self.field.scale))
        
        robot_rect = pygame.Rect(0, 0, sw, sh)
        robot_rect.center = (sx, sy)

        # Check against all solid objects registered in the field
        for solid_rect in self.field.get_solid_rects():
            if robot_rect.colliderect(solid_rect):
                return True
        return False

    def update(self, dt: float):
        """
        Advance physics by dt seconds with obstacle collision handling.
        Called from the main thread every frame.
        """
        with self._lock:
            # Turn processing
            self.heading = (self.heading + self.turn_speed * dt) % 360

            # Calculate proposed movement vectors
            # 0° = North (+Y), 90° = East (+X)
            rad = math.radians(self.heading)
            move_x = math.sin(rad) * self.speed * dt
            move_y = math.cos(rad) * self.speed * dt

            hw, hh = self.width / 2, self.height / 2
            margin = 1.2

            # --- Collision Resolution with Sliding Mechanics ---
            # 1. Try moving along the X axis alone (Left/Right)
            orig_x = self.x
            proposed_x = self.x + move_x
            max_x_bound = 72.0 - hw - margin
            min_x_bound = -72.0 + hw + margin
            proposed_x = max(min_x_bound, min(max_x_bound, proposed_x))
            
            if not self._is_colliding(proposed_x, self.y):
                self.x = proposed_x

            # 2. Try moving along the Y axis alone (Forward/Backward)
            orig_y = self.y
            proposed_y = self.y + move_y
            max_y_bound = 72.0 - hh - margin
            min_y_bound = -72.0 + hh + margin
            proposed_y = max(min_y_bound, min(max_y_bound, proposed_y))
            
            if not self._is_colliding(self.x, proposed_y):
                self.y = proposed_y

            # --- Check motion completion ---
            if self._motion_type == "drive":
                dx   = self.x - self._motion_start_x
                dy   = self.y - self._motion_start_y
                dist = math.hypot(dx, dy)

                # Stuck detection (if we hit a wall/object, dist stops increasing)
                if abs(dist - self._prev_dist) < 0.02:
                    self._stuck_timer += dt
                    if self._stuck_timer > 0.6:
                        self._finish_motion()
                else:
                    self._stuck_timer = 0.0
                self._prev_dist = dist

                if dist >= self._motion_target - 0.25:
                    self._finish_motion()

            elif self._motion_type == "turn":
                diff = _angle_diff(self.heading, self._motion_target)
                if abs(diff) < 0.6:
                    self.heading    = self._motion_target
                    self._finish_motion()
                else:
                    # Continuously re-aim to prevent overshoot
                    self.turn_speed = math.copysign(self._motion_speed, diff)

        # Trail
        if config.TRAIL_ENABLED:
            self._trail_counter += 1
            if self._trail_counter >= config.TRAIL_INTERVAL:
                self._trail_counter = 0
                # Map trail coordinates safely to screen position
                with self._lock:
                    old_x = 72.0 + self.x
                    old_y = 72.0 - self.y
                sx, sy = self.field.field_to_screen(old_x, old_y)
                self._trail.append((sx, sy))
                if len(self._trail) > config.TRAIL_MAX_LEN:
                    self._trail.pop(0)

    def _finish_motion(self):
        """Stop movement and signal waiting auton thread. Call under lock."""
        self.speed      = 0.0
        self.turn_speed = 0.0
        self._motion_type = None
        self._motion_event.set()

    # -----------------------------------------------------------------------
    def draw(self, screen: pygame.Surface):
        """Render trail and robot onto screen."""
        # Trail
        if len(self._trail) > 1:
            for i, pt in enumerate(self._trail):
                r, g, b = config.TRAIL_COLOR
                color = (r, g, b)
                pygame.draw.circle(screen, color, pt, 2)

        with self._lock:
            x, y, heading = self.x, self.y, self.heading

        # Convert back to absolute field inches for screen projection
        old_x = 72.0 + x
        old_y = 72.0 - y
        sx, sy = self.field.field_to_screen(old_x, old_y)
        
        sw = max(4, int(self.width  * self.field.scale))
        sh = max(4, int(self.height * self.field.scale))

        # Robot surface (unrotated)
        surf = pygame.Surface((sw, sh), pygame.SRCALPHA)

        # Body
        pygame.draw.rect(surf, self.color, (0, 0, sw, sh), border_radius=4)
        # Outline
        pygame.draw.rect(surf, self.accent, (0, 0, sw, sh), 2, border_radius=4)
        # Front stripe (top edge = front of robot before rotation)
        stripe_h = max(3, sh // 7)
        pygame.draw.rect(surf, self.accent, (sw // 5, 2, sw * 3 // 5, stripe_h),
                         border_radius=2)
        # Center dot
        pygame.draw.circle(surf, self.accent, (sw // 2, sh // 2), 3)

        # Rotate: pygame rotates CCW, our heading is CW from north
        rotated = pygame.transform.rotate(surf, -heading)
        rect    = rotated.get_rect(center=(sx, sy))
        screen.blit(rotated, rect)

        # Heading arrow
        rad  = math.radians(heading)
        dist = max(sw, sh) // 2 + 14
        ex   = sx + int(math.sin(rad) * dist)
        ey   = sy - int(math.cos(rad) * dist)
        pygame.draw.line(screen, (255, 240, 60), (sx, sy), (ex, ey), 2)
        pygame.draw.circle(screen, (255, 240, 60), (ex, ey), 3)

    # -----------------------------------------------------------------------
    #  AUTONOMOUS API  (blocking — run from auton thread)
    # -----------------------------------------------------------------------

    def drive_for(self, inches: float, speed: float = None):
        """
        Drive straight.
          inches > 0  → forward
          inches < 0  → backward
          speed       → inches/sec  (default = max_speed from config)
        """
        if speed is None:
            speed = self.max_speed
        speed = min(abs(float(speed)), self.max_speed)
        if inches == 0:
            return

        with self._lock:
            self._motion_event.clear()
            self._motion_start_x = self.x
            self._motion_start_y = self.y
            self._motion_target  = abs(float(inches))
            self._motion_type    = "drive"
            self._motion_speed   = speed
            self._prev_dist      = 0.0
            self._stuck_timer    = 0.0
            self.speed           = math.copysign(speed, inches)
            self.turn_speed      = 0.0

        self._motion_event.wait()

    def turn_to(self, target_heading: float, speed: float = None):
        """
        Rotate to an absolute compass heading.
          0   = North (forward, +Y)   90  = East (right, +X)
          180 = South (backward)      270 = West (left)
        """
        if speed is None:
            speed = self.max_turn_speed
        speed  = min(abs(float(speed)), self.max_turn_speed)
        target = float(target_heading) % 360

        with self._lock:
            diff = _angle_diff(self.heading, target)
            if abs(diff) < 0.5:
                return
            self._motion_event.clear()
            self._motion_target = target
            self._motion_type   = "turn"
            self._motion_speed  = speed
            self.turn_speed     = math.copysign(speed, diff)
            self.speed          = 0.0

        self._motion_event.wait()

    def turn_for(self, degrees: float, speed: float = None):
        """
        Rotate relative to current heading.
          degrees > 0 → clockwise
          degrees < 0 → counter-clockwise
        """
        with self._lock:
            current = self.heading
        self.turn_to(current + degrees, speed)

    def wait(self, seconds: float):
        """Pause autonomous execution for the given number of seconds."""
        with self._lock:
            self.speed      = 0.0
            self.turn_speed = 0.0
            self._motion_type = None
        time.sleep(float(seconds))

    def stop(self):
        """Stop all movement immediately."""
        with self._lock:
            self.speed      = 0.0
            self.turn_speed = 0.0
            self._motion_type = None
        self._motion_event.set()

    # -----------------------------------------------------------------------
    #  SENSOR / ODOMETRY API
    # -----------------------------------------------------------------------

    def get_x(self) -> float:
        """X position: inches right from center (negative = left)."""
        with self._lock:
            return self.x

    def get_y(self) -> float:
        """Y position: inches forward from center (negative = backward)."""
        with self._lock:
            return self.y

    def get_heading(self) -> float:
        """Current heading in degrees (0 = north)."""
        with self._lock:
            return self.heading

    def set_position(self, x: float, y: float, heading: float = None):
        """Override odometry position (using center-based coordinates)."""
        with self._lock:
            self.x = float(x)
            self.y = float(y)
            if heading is not None:
                self.heading = float(heading) % 360


# ============================================================
#  VEX SIMULATOR - CONFIG
#  Edit this file to customize your robot and field
# ============================================================

# --- Display ---
SCALE          = 5        # pixels per inch (increase = bigger field on screen)
FIELD_W_IN     = 144     # field width  in inches (standard VEX = 144")
FIELD_H_IN     = 144  # field height in inches
PANEL_W        = 190      # left HUD panel width in pixels
FIELD_MARGIN   = 12       # gap between panel and field edge

WINDOW_W = PANEL_W + FIELD_MARGIN + FIELD_W_IN * SCALE + FIELD_MARGIN
WINDOW_H = FIELD_MARGIN + FIELD_H_IN * SCALE + FIELD_MARGIN

FIELD_OFFSET_X = PANEL_W + FIELD_MARGIN
FIELD_OFFSET_Y = FIELD_MARGIN

BG_COLOR = (12, 12, 20)

# --- Robot ---
# Customize your robot here!
ROBOT_CONFIG = {
    "name"          : "MyRobot",
    "width"         : 14,           # inches
    "height"        : 14,           # inches
    "color"         : (30, 120, 255),  # body color  (R, G, B)
    "accent_color"  : (255, 255, 255), # stripe/detail color
    "max_speed"     : 48,           # inches/second  (real VEX ~48 in/s)
    "max_turn_speed": 200,          # degrees/second
    "start_x"       : -48.0,        # X: inches right from center (Old 24" from left = -48" from center)
    "start_y"       : -48.0,        # Y: inches forward from center (Old 120" from top = -48" from center)
    "start_heading" : 0.0,          # degrees  (0 = north/up)
}

# --- Trail ---
TRAIL_ENABLED  = True
TRAIL_COLOR    = (80, 160, 255)
TRAIL_MAX_LEN  = 800   # max trail dots
TRAIL_INTERVAL = 3     # frames between trail dots