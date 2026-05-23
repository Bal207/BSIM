"""
main.py — VEX Robotics 2D Simulator
=====================================
Controls:
  W / ↑       Drive forward
  S / ↓       Drive backward
  A / ←       Turn left
  D / →       Turn right
  SPACE       Run autonomous (loads auton.py live)
  R           Reset robot to start
  T           Toggle trail
  Q / ESC     Quit
"""

import pygame
import sys
import math
import threading
import importlib.util
import os

from field import Field
from robot import Robot
import config


# ---------------------------------------------------------------------------
def load_auton():
    """Dynamically import auton.py so edits take effect each SPACE press."""
    path = os.path.join(os.path.dirname(__file__), "auton.py")
    if not os.path.exists(path):
        return None, "auton.py not found!"
    try:
        spec = importlib.util.spec_from_file_location("auton", path)
        mod  = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if not hasattr(mod, "autonomous"):
            return None, "auton.py has no autonomous() function"
        return mod, "OK"
    except Exception as e:
        return None, f"Syntax error: {e}"


def run_auton(mod, robot):
    """Target function for the autonomous thread."""
    try:
        mod.autonomous(robot)
    except Exception as e:
        print(f"[Auton] Runtime error: {e}")
    finally:
        robot.stop()


# ---------------------------------------------------------------------------
def draw_panel(screen, robot, mode, auton_status, trail_on,
               font_title, font_med, font_sm, fps):
    """Draw the left HUD panel."""
    W = config.PANEL_W
    H = config.WINDOW_H

    # Background
    pygame.draw.rect(screen, (16, 16, 28), (0, 0, W, H))
    pygame.draw.line(screen, (50, 55, 80), (W - 1, 0), (W - 1, H), 2)

    y = 12

    # ---- Title ----
    title = font_title.render("VEX SIM", True, (0, 180, 255))
    screen.blit(title, (W // 2 - title.get_width() // 2, y))
    y += title.get_height() + 4

    version = font_sm.render("2D Robotics Simulator", True, (80, 90, 120))
    screen.blit(version, (W // 2 - version.get_width() // 2, y))
    y += version.get_height() + 10

    pygame.draw.line(screen, (40, 45, 70), (10, y), (W - 10, y))
    y += 8

    # ---- Mode badge ----
    mode_color = (20, 200, 100) if mode == "driver" else (240, 180, 20)
    mode_label = "● DRIVER" if mode == "driver" else "▶ AUTON"
    badge = font_med.render(mode_label, True, mode_color)
    screen.blit(badge, (W // 2 - badge.get_width() // 2, y))
    y += badge.get_height() + 6

    # Auton status
    st_color = {
        "Ready"    : (100, 110, 140),
        "Running"  : (60,  210, 110),
        "Done"     : (60,  180, 255),
        "Stopped"  : (220, 100, 60),
    }.get(auton_status, (180, 180, 180))
    st = font_sm.render(auton_status, True, st_color)
    screen.blit(st, (W // 2 - st.get_width() // 2, y))
    y += st.get_height() + 10

    pygame.draw.line(screen, (40, 45, 70), (10, y), (W - 10, y))
    y += 10

    # ---- Robot stats ----
    def stat_row(label, value, val_color=(140, 220, 255)):
        nonlocal y
        lbl = font_sm.render(label, True, (80, 90, 120))
        screen.blit(lbl, (12, y))
        val = font_sm.render(value, True, val_color)
        screen.blit(val, (W - val.get_width() - 10, y))
        y += lbl.get_height() + 3

    with robot._lock:
        rx, ry, rh = robot.x, robot.y, robot.heading
        rs = abs(robot.speed)
        mtype = robot._motion_type

    stat_row("X",       f"{rx:.1f} in")
    stat_row("Y",       f"{ry:.1f} in")
    stat_row("Heading", f"{rh:.1f}°", (255, 210, 80))
    stat_row("Speed",   f"{rs:.1f} in/s", (80, 230, 130))
    stat_row("Motion",  mtype if mtype else "idle", (200, 200, 200))
    stat_row("FPS",     f"{fps:.0f}", (120, 120, 160))

    y += 4
    pygame.draw.line(screen, (40, 45, 70), (10, y), (W - 10, y))
    y += 10

    # ---- Controls ----
    ctrl_title = font_sm.render("CONTROLS", True, (80, 90, 120))
    screen.blit(ctrl_title, (12, y))
    y += ctrl_title.get_height() + 5

    controls = [
        ("WASD / Arrows", "Drive"),
        ("SPACE",         "Run Auton"),
        ("R",             "Reset"),
        ("T",             "Trail on/off"),
        ("ESC / Q",       "Quit"),
    ]
    for key, action in controls:
        k = font_sm.render(f"[{key}]", True, (200, 195, 70))
        a = font_sm.render(action, True, (160, 160, 180))
        screen.blit(k, (12, y))
        screen.blit(a, (W - a.get_width() - 10, y))
        y += k.get_height() + 3

    y += 4
    pygame.draw.line(screen, (40, 45, 70), (10, y), (W - 10, y))
    y += 10

    # ---- Robot config summary ----
    cfg_title = font_sm.render("ROBOT CONFIG", True, (80, 90, 120))
    screen.blit(cfg_title, (12, y))
    y += cfg_title.get_height() + 5

    cfg = config.ROBOT_CONFIG
    stat_row("Size",      f"{cfg['width']}×{cfg['height']} in")
    stat_row("Max spd",   f"{cfg['max_speed']} in/s")
    stat_row("Max turn",  f"{cfg['max_turn_speed']}°/s")

    # Trail toggle indicator
    trail_txt = font_sm.render(f"Trail: {'ON' if trail_on else 'OFF'}",
                               True, (80, 160, 255) if trail_on else (100, 100, 130))
    screen.blit(trail_txt, (12, y + 4))


# ---------------------------------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((config.WINDOW_W, config.WINDOW_H))
    pygame.display.set_caption("VEX Robotics 2D Simulator")
    clock  = pygame.time.Clock()

    field = Field()
    robot = Robot(config.ROBOT_CONFIG, field)

    font_title = pygame.font.SysFont("consolas", 22, bold=True)
    font_med   = pygame.font.SysFont("consolas", 17, bold=True)
    font_sm    = pygame.font.SysFont("consolas", 13)

    mode         = "driver"
    auton_status = "Ready"
    auton_thread = None
    trail_on     = config.TRAIL_ENABLED
    fps          = 60.0

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        dt = min(dt, 0.05)   # safety cap
        fps = clock.get_fps()

        # ---- Events ----
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False

                elif event.key == pygame.K_r:
                    robot.stop()
                    if auton_thread and auton_thread.is_alive():
                        # Signal stop; thread will end after robot.stop()
                        pass
                    robot.reset()
                    mode         = "driver"
                    auton_status = "Ready"

                elif event.key == pygame.K_t:
                    trail_on = not trail_on
                    config.TRAIL_ENABLED = trail_on
                    if not trail_on:
                        robot._trail.clear()

                elif event.key == pygame.K_SPACE:
                    if mode == "driver":
                        mod, err = load_auton()
                        if mod is None:
                            auton_status = err
                            print(f"[Auton] {err}")
                        else:
                            robot.reset()
                            mode         = "auton"
                            auton_status = "Running"
                            auton_thread = threading.Thread(
                                target=run_auton,
                                args=(mod, robot),
                                daemon=True,
                                name="AutonomousThread"
                            )
                            auton_thread.start()
                    else:
                        # Stop auton mid-run
                        robot.stop()
                        mode         = "driver"
                        auton_status = "Stopped"

        # ---- Driver control ----
        if mode == "driver":
            keys  = pygame.key.get_pressed()
            fwd   = 0
            turn  = 0
            if keys[pygame.K_w] or keys[pygame.K_UP]:    fwd  =  1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:  fwd  = -1
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:  turn = -1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: turn =  1
            robot.drive_input(fwd, turn, dt)

        # ---- Auto-detect auton finish ----
        if mode == "auton" and auton_thread and not auton_thread.is_alive():
            mode         = "driver"
            auton_status = "Done"

        # ---- Physics ----
        robot.update(dt)

        # ---- Draw ----
        screen.fill(config.BG_COLOR)
        field.draw(screen)
        robot.draw(screen)
        draw_panel(screen, robot, mode, auton_status, trail_on,
                   font_title, font_med, font_sm, fps)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()