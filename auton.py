# ============================================================
#  auton.py  —  YOUR AUTONOMOUS ROUTINE
# ============================================================
#
#  Edit this file to program your robot's autonomous routine.
#  Press  SPACE  in the simulator to run it.
#  Press  R      to reset and try again.
#
# ------------------------------------------------------------
#  MOVEMENT COMMANDS  (all distances in inches, angles in degrees)
#
#    robot.drive_for(inches)              Drive forward (negative = backward)
#    robot.drive_for(inches, speed=30)    Drive at custom speed (in/s)
#
#    robot.turn_to(heading)               Turn to absolute compass heading
#                                           0=North  90=East  180=South  270=West
#    robot.turn_for(degrees)              Turn relative  (+ clockwise, - counter-clockwise)
#    robot.turn_for(degrees, speed=120)   Turn at custom speed (deg/s)
#
#    robot.wait(seconds)                  Pause for given time
#    robot.stop()                         Stop immediately
#
# ------------------------------------------------------------
#  SENSOR / ODOMETRY
#
#    robot.get_x()        → X inches from left wall
#    robot.get_y()        → Y inches from top wall
#    robot.get_heading()  → current heading in degrees
#
#    robot.set_position(x, y)            Reset odometry to known location
#    robot.set_position(x, y, heading)   Reset with heading too
#
# ============================================================


def autonomous(robot):
    # ---- Example: drive a square ----
    robot.set_position(-48, 0, 0);
    for _ in range(4):
        robot.drive_for(24)     # drive 24 inches forward
        robot.turn_for(90)      # rotate 90° clockwise

    robot.wait(0.3)

    # ---- Example: conditional logic with sensors ----
    if robot.get_x() < 40:
        robot.drive_for(12)

    robot.stop()


# ============================================================
#  MORE EXAMPLES  (uncomment to try)
# ============================================================

# --- Simple forward-and-back ---
# def autonomous(robot):
#     robot.drive_for(36)
#     robot.wait(0.5)
#     robot.drive_for(-36)

# --- Turn to face north then drive ---
# def autonomous(robot):
#     robot.turn_to(0)
#     robot.drive_for(48)

# --- Loop using sensor feedback ---
# def autonomous(robot):
#     while robot.get_y() > 72:
#         robot.drive_for(6)
#     robot.stop()

# --- Diagonal path ---
# def autonomous(robot):
#     robot.turn_to(45)     # face northeast
#     robot.drive_for(34)   # ~24" diagonal
#     robot.turn_to(0)

# --- Slow precision move ---
# def autonomous(robot):
#     robot.drive_for(12, speed=15)   # creep forward slowly
#     robot.turn_for(90, speed=60)    # slow turn