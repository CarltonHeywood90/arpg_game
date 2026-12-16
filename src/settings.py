TILE_SIZE = 48
FPS = 60

# Arena grid dimensions (16 columns x 12 rows -> 768x576 window)
GRID_COLS = 16
GRID_ROWS = 12
SCREEN_WIDTH = GRID_COLS * TILE_SIZE
SCREEN_HEIGHT = GRID_ROWS * TILE_SIZE

PLAYER_SPEED = 220  # pixels per second
ENEMY_SPEED = 115   # slightly slower than player so kiting feels fair
ENEMY_AGGRO_RADIUS = TILE_SIZE * 5  # starts chasing when player is within 5 tiles

# Fallback colors if PNG assets aren't sliced yet
COLOR_DIRT = (155, 118, 83)
COLOR_DIRT_ALT = (146, 110, 76)
COLOR_STOCKADE = (92, 58, 33)
COLOR_STOCKADE_TOP = (128, 84, 50)
COLOR_PLAYER = (68, 150, 92)
COLOR_ENEMY = (122, 168, 66)
COLOR_BG = (30, 26, 23)

#Combat Settings
SWORD_REACH = 48          # pixels forward from player hitbox edge
SWORD_THICKNESS = 30      # hitbox width perpendicular to thrust
SWORD_ACTIVE_TIME = 0.22  # slightly longer thrust so mid-swing frames are easier to catch
SWORD_COOLDOWN = 0.26
ENEMY_KNOCKBACK = 180     # pixels/sec impulse on hit
ENEMY_HIT_FLASH = 0.12    # seconds of hit feedback
ENEMY_INVULN_TIME = 0.22  # prevents multi-frame double hits from one thrust