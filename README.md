# 16-Bit ARPG (Vertical Slice)

A top-down 2D action RPG built in Python and Pygame (`pygame-ce`), featuring three interconnected worlds, three unlockable relics, room-to-room camera transitions, and a boss encounter in the Ashen Forge.

## Worlds & Relics

- **Training Courtyard**: Starting area introducing movement, sword thrusts, knockback, and health drops.
- **World 1 — Ironwood**: Dodge briar spitters, boar chargers, and spike traps while earning the **Windstep Boots** (dash through hazards).
- **World 2 — Sunken Bastion**: Face crossbow sentries and frontal shield guards with the **Aegis Buckler** (parry melee attacks and reflect bolts).
- **World 3 — Ashen Forge**: Solve the chakram brazier puzzle, cross the magma bridge, and defeat the **Forge Warden** using the **Ember Chakram** (boomerang throw that hits outbound and on return).

Cleared rooms stay cleared as you backtrack.

## Controls

- **Move**: `WASD` or Arrow Keys
- **Sword Thrust**: `Space`
- **Dash** *(Windstep Boots)*: `Left Shift` / `Right Shift`
- **Parry & Reflect** *(Aegis Buckler)*: `E`, `K`, or Right-Click
- **Throw Chakram** *(Ember Chakram)*: `F`, `J`, or Middle-Click
- **Mute / Unmute Audio**: `M`
- **Restart**: `R`
- **Quit**: `Esc`

## Getting Started

1. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   # Windows (PowerShell)
   .\venv\Scripts\Activate.ps1
   # macOS / Linux
   source venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the game**
   ```bash
   python src/main.py
   ```

## Optional Audio

The game runs cleanly with zero audio files required. To add sound effects or music, drop `.wav`, `.ogg`, or `.mp3` files into:

- `assets/audio/sfx/` — `sword_swing`, `enemy_hit`, `player_hit`, `dash`, `parry`, `chakram_throw`, `brazier_lit`, `pickup`, `relic`, `door`, `defeat`, `victory`
- `assets/audio/music/` — `courtyard`, `ironwood`, `bastion`, `forge`, `boss`

## Project Layout

```text
src/
  settings.py      # Constants, balance tuning, and asset paths
  physics.py       # Movement, collision, and facing vectors
  entity.py        # Shared Character base class (HP, invuln, animation)
  player.py        # Player controls, sword thrust, dash, parry, chakram
  enemy.py         # Base Enemy AI, contact attacks, and stun hook
  enemies.py       # World-specific archetypes and Forge Warden boss
  chakram.py       # Boomerang Ember Chakram projectile
  projectiles.py   # Enemy bolts and orbs
  pickup.py        # Heart health drops
  camera.py        # Room-clamped camera
  arena.py         # Tilemap loading, doors, spikes, and relic pedestals
  world.py         # Room graph, flags, and cleared-room persistence
  audio.py         # Crash-safe optional SFX/music manager
  main.py          # Game loop, combat resolution, and HUD
data/rooms/        # 24x16 JSON room definitions
assets/            # Sprites, tiles, and optional audio files
```

## Notes

This is a playable vertical slice. If you're checking it out and would like to see more worlds, custom art, and expanded content, feedback and optional support are always welcome.
