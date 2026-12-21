from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ASSET_ROOT = BASE_DIR / "assets"
TILES_DIR = ASSET_ROOT / "tiles"
SPRITES_DIR = ASSET_ROOT / "sprites"
ROOMS_DIR = BASE_DIR / "data" / "rooms"
START_ROOM = "courtyard"

TILE_SIZE = 48
FPS = 60

# Viewport grid dimensions (16 columns x 12 rows -> 768x576 window)
GRID_COLS = 16
GRID_ROWS = 12
SCREEN_WIDTH = GRID_COLS * TILE_SIZE
SCREEN_HEIGHT = GRID_ROWS * TILE_SIZE

# Camera follow responsiveness (higher = snappier)
CAMERA_LERP_SPEED = 10.0

PLAYER_SPEED = 220  # pixels per second
ENEMY_SPEED = 115   # slightly slower than player so kiting feels fair
ENEMY_AGGRO_RADIUS = TILE_SIZE * 5  # starts chasing when player is within 5 tiles

# Fallback colors if PNG assets aren't sliced yet
COLOR_DIRT = (155, 118, 83)
COLOR_DIRT_ALT = (146, 110, 76)
COLOR_STOCKADE = (92, 58, 33)
COLOR_STOCKADE_TOP = (128, 84, 50)
COLOR_DOOR = (64, 44, 28)
COLOR_PLAYER = (68, 150, 92)
COLOR_ENEMY = (122, 168, 66)
COLOR_BG = (30, 26, 23)

# Player combat & health settings
PLAYER_MAX_HP = 5
PLAYER_INVULN_TIME = 0.75
PLAYER_KNOCKBACK = 22     # pixels pushed per hit (single-frame burst)
SWORD_REACH = 48          # pixels forward from player hitbox edge
SWORD_THICKNESS = 30      # hitbox width perpendicular to thrust
SWORD_ACTIVE_TIME = 0.22  # slightly longer thrust so mid-swing frames are easier to catch
SWORD_COOLDOWN = 0.26

# World 1 relic: Windstep Boots (dash)
DASH_SPEED = 540          # pixels per second during dash
DASH_DURATION = 0.16      # seconds
DASH_COOLDOWN = 0.55      # seconds

# Enemy combat & health settings
ENEMY_MAX_HP = 2
ENEMY_CONTACT_DAMAGE = 1
ENEMY_ATTACK_COOLDOWN = 0.6
ENEMY_KNOCKBACK = 18      # pixels pushed per hit (single-frame burst)
ENEMY_HIT_FLASH = 0.12    # seconds of hit feedback
ENEMY_INVULN_TIME = 0.22  # prevents multi-frame double hits from one thrust

# World 1 hazards & archetypes
SPIKE_DAMAGE = 1
ORB_SPEED = 190
ORB_DAMAGE = 1
SPITTER_FIRE_INTERVAL = 2.1
CHARGER_SPEED = 320
CHARGER_TELEGRAPH_TIME = 0.55
CHARGER_STUN_TIME = 0.7

# Pickup drops
HEALTH_DROP_CHANCE = 0.75     # 50% chance on enemy defeat
HEALTH_DROP_AMOUNT = 1
HEALTH_DROP_LIFETIME = 12.0  # seconds before despawning (blinks in last 2s)

# Debug toggles
SHOW_DEBUG_HITBOXES = False  # set True to draw sword reach & enemy hit-flash boxes
