"""
field.py — Loads or generates the VEX field surface.

To use your own field image, drop a file named  field.png
into the same folder as main.py.  It will be scaled to fit automatically.

If no image is found, a clean default field is generated.
"""

import pygame
import os
import config


class Field:
    def __init__(self):
        self.width_in  = config.FIELD_W_IN
        self.height_in = config.FIELD_H_IN
        self.scale     = config.SCALE
        self.offset_x  = config.FIELD_OFFSET_X
        self.offset_y  = config.FIELD_OFFSET_Y

        self._surface = self._load_or_generate()

        # --- Collidable Objects ---
        # Stores tuples of (x_in, y_in, width_in, height_in)
        # --- Collidable Objects (6x6 inch perfectly centered) ---
        self.solid_objects = [
            (66.2, 68, 6, 6),       # Center Black (0)
            (43.6, 22, 6, 6),       # Top-Left Black (4)
            (21, 45, 6, 6),       # Mid-Left Black (1)
            (111.3, 91, 6, 6),      # Mid-Right Black (1)
            (88.7, 114, 6, 6),      # Bottom-Right Black (4)
            (89, 21.8, 6, 6),       # Top Blue (3)
            (111, 45, 6, 6),      # Right Blue (2)
            (21.3, 91.5, 6, 6),       # Left Red (2)
            (44, 114.3, 6, 6)       # Bottom Red (3)
        ]
# --- Blue Hexagons (Blue Alliance Goals) ---

# --- Red Hexagons (Red Alliance Goals) ---        # Set to True to see magenta outlines while you map your objects
        self.debug_draw_solids = False

    # ------------------------------------------------------------------
    def add_solid_object(self, x_in, y_in, w_in, h_in):
        """Define an invisible solid rectangular obstacle in field inches."""
        self.solid_objects.append((x_in, y_in, w_in, h_in))

    def get_solid_rects(self):
        """Returns a list of pygame.Rect objects in SCREEN coordinates for collision math."""
        rects = []
        for (x, y, w, h) in self.solid_objects:
            sx, sy = self.field_to_screen(x, y)
            sw = int(w * self.scale)
            sh = int(h * self.scale)
            rects.append(pygame.Rect(sx, sy, sw, sh))
        return rects

    # ------------------------------------------------------------------
    def _load_or_generate(self):
        w = self.width_in  * self.scale
        h = self.height_in * self.scale

        img_path = os.path.join(os.path.dirname(__file__), "field.png")
        if os.path.exists(img_path):
            try:
                img = pygame.image.load(img_path).convert()
                return pygame.transform.scale(img, (w, h))
            except Exception as e:
                print(f"[Field] Could not load field.png: {e} — using default")

        return self._generate_default(w, h)

    # ------------------------------------------------------------------
    def _generate_default(self, w, h):
        """Draw a clean top-down VEX-style field."""
        surf = pygame.Surface((w, h))

        tile_px = self.scale * 24          # 24-inch tiles → 6×6 grid

        # --- Alternating tile base ---
        TILE_A = (58,  88,  58)
        TILE_B = (50,  74,  50)
        for row in range(6):
            for col in range(6):
                color = TILE_A if (row + col) % 2 == 0 else TILE_B
                pygame.draw.rect(surf, color,
                                 (col * tile_px, row * tile_px, tile_px, tile_px))

        # --- Grid lines ---
        GRID = (42, 62, 42)
        for i in range(7):
            pygame.draw.line(surf, GRID, (i * tile_px, 0), (i * tile_px, h), 1)
            pygame.draw.line(surf, GRID, (0, i * tile_px), (w, i * tile_px), 1)

        # --- Center cross ---
        pygame.draw.line(surf, (70, 110, 70), (w // 2, 0),   (w // 2, h),   2)
        pygame.draw.line(surf, (70, 110, 70), (0,   h // 2), (w,   h // 2), 2)
        pygame.draw.circle(surf, (80, 125, 80), (w // 2, h // 2), 18, 2)

        # --- Alliance zones (transparent overlay) ---
        def tinted_rect(surface, color_rgba, rect):
            s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
            s.fill(color_rgba)
            surface.blit(s, (rect[0], rect[1]))

        zone = tile_px * 2
        wall = 6   # wall thickness in pixels
        tinted_rect(surf, (210, 50, 50,  55), (wall, wall, zone, zone))                        # red top-left
        tinted_rect(surf, (50,  90, 210, 55), (w - wall - zone, h - wall - zone, zone, zone))  # blue bot-right

        # --- Boundary walls ---
        WALL = (190, 190, 190)
        pygame.draw.rect(surf, WALL, (0,       0,       w, wall))
        pygame.draw.rect(surf, WALL, (0,       h - wall, w, wall))
        pygame.draw.rect(surf, WALL, (0,       0,       wall, h))
        pygame.draw.rect(surf, WALL, (w - wall, 0,      wall, h))

        # --- Some game objects (rings / goals) ---
        ring_positions = [
            (w // 2,        tile_px * 1),
            (w // 2,        h - tile_px),
            (tile_px,       h // 2),
            (w - tile_px,   h // 2),
        ]
        for rx, ry in ring_positions:
            pygame.draw.circle(surf, (220, 160, 20), (rx, ry), 10, 3)

        return surf

    # ------------------------------------------------------------------
    def draw(self, screen):
        screen.blit(self._surface, (self.offset_x, self.offset_y))
        
        # Field border
        pygame.draw.rect(screen, (100, 100, 100),
                         (self.offset_x, self.offset_y,
                          self.width_in * self.scale, self.height_in * self.scale), 2)

        # Draw invisible hitboxes if debug mode is ON
        if self.debug_draw_solids:
            for rect in self.get_solid_rects():
                # Draws a 2px magenta border around the collidable area
                pygame.draw.rect(screen, (255, 0, 255), rect, 2) 

    # ------------------------------------------------------------------
    def field_to_screen(self, fx, fy):
        """Convert field-inch coordinates → screen pixel coordinates."""
        return (int(fx * self.scale + self.offset_x),
                int(fy * self.scale + self.offset_y))

    def screen_to_field(self, sx, sy):
        """Convert screen pixels → field inches."""
        return ((sx - self.offset_x) / self.scale,
                (sy - self.offset_y) / self.scale)