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

# World 2 relic: Aegis Buckler (parry & reflect)
PARRY_DURATION = 0.34     # generous active parry window (seconds)
PARRY_COOLDOWN = 0.45     # seconds
PARRY_RADIUS = 38         # radius around player that reflects orbs / staggers foes
PARRY_STUN_TIME = 1.6     # seconds an enemy is staggered after being parried
REFLECT_SPEED_MULT = 1.45 # reflected projectiles fly back faster

# Enemy combat & health settings
ENEMY_MAX_HP = 2          # 2-hit goblins
ENEMY_CONTACT_DAMAGE = 1
ENEMY_ATTACK_COOLDOWN = 0.6
ENEMY_KNOCKBACK = 18      # pixels pushed per hit (single-frame burst)
ENEMY_HIT_FLASH = 0.12    # seconds of hit feedback
ENEMY_INVULN_TIME = 0.22  # prevents multi-frame double hits from one thrust

# World 1 & 2 hazards / archetypes
SPIKE_DAMAGE = 1
ORB_SPEED = 190
ORB_DAMAGE = 1
SPITTER_FIRE_INTERVAL = 2.1
SENTRY_BOLT_SPEED = 265
SENTRY_FIRE_INTERVAL = 1.75
CHARGER_SPEED = 320
CHARGER_TELEGRAPH_TIME = 0.55
CHARGER_STUN_TIME = 0.7

# Pickup drops
HEALTH_DROP_CHANCE = 0.75    # 75% heart drops on enemy defeat
HEALTH_DROP_AMOUNT = 1
HEALTH_DROP_LIFETIME = 12.0  # seconds before despawning (blinks in last 2s)

# Debug toggles
SHOW_DEBUG_HITBOXES = False  # set True to draw sword reach & enemy hit-flash boxes

# Ember Chakram (World 3 / Vault relic)
CHAKRAM_SPEED = 360.0
CHAKRAM_RETURN_SPEED = 420.0
CHAKRAM_MAX_RANGE = 220.0
CHAKRAM_RADIUS = 9
CHAKRAM_DAMAGE = 1
CHAKRAM_COOLDOWN = 0.55

# --- World 3: Ashen Forge ---
FORGE_ACCENT_COLOR = (255, 118, 42)
FORGE_EMBER_COLOR = (255, 204, 88)
FORGE_ASH_COLOR = (58, 46, 48)
FORGE_STONE_TINT = (92, 68, 66)

CINDER_IMP_HP = 2
CINDER_IMP_SPEED = 96.0
CINDER_IMP_DASH_SPEED = 245.0
CINDER_IMP_DASH_TIME = 0.22
CINDER_IMP_DASH_COOLDOWN = 1.35
CINDER_IMP_TELEGRAPH_TIME = 0.30
CINDER_IMP_AGGRO_RANGE = 230.0
CINDER_IMP_STUN_COLOR = (255, 232, 160)

FORGE_WARDEN_HP = 12
FORGE_WARDEN_SPEED = 64.0
FORGE_WARDEN_DASH_SPEED = 265.0
FORGE_WARDEN_DASH_TIME = 0.36
FORGE_WARDEN_TELEGRAPH_TIME = 0.55
FORGE_WARDEN_ATTACK_COOLDOWN = 1.15
FORGE_WARDEN_BOLT_SPEED = 185.0
FORGE_WARDEN_BOLT_COUNT = 5
FORGE_WARDEN_BOLT_SPREAD_DEG = 56.0
FORGE_WARDEN_BOLT_RADIUS = 6
FORGE_WARDEN_BOLT_DAMAGE = 1

BRAZIER_RADIUS = 10
BRAZIER_UNLIT_COLOR = (74, 62, 60)
BRAZIER_LIT_OUTER = (255, 108, 36)
BRAZIER_LIT_INNER = (255, 224, 112)

AUDIO_DIR = ASSET_ROOT / "audio"
SFX_DIR = AUDIO_DIR / "sfx"
MUSIC_DIR = AUDIO_DIR / "music"
