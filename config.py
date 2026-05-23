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
    "width"         : 14,           
    "height"        : 14,           
    "track_width"   : 11.5,         # Add this line!
    "color"         : (30, 120, 255),  
    "accent_color"  : (255, 255, 255), 
    "max_speed"     : 48,           
    "max_turn_speed": 180,          
    "start_x"       : -48.0,        
    "start_y"       : -48.0,        
    "start_heading" : 0.0,          
}

# --- Trail ---
TRAIL_ENABLED  = True
TRAIL_COLOR    = (80, 160, 255)
TRAIL_MAX_LEN  = 800   # max trail dots
TRAIL_INTERVAL = 3     # frames between trail dots