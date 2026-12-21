"""Enemy factory registration snippet for src/world.py."""

from __future__ import annotations

try:
    from enemies import CinderImp, ForgeWarden
except ImportError:
    CinderImp = None  # type: ignore[assignment]
    ForgeWarden = None  # type: ignore[assignment]


def register_world3_enemies(enemy_factory: dict) -> dict:
    """Merge World 3 enemy constructors into your existing factory dict."""
    enemy_factory["cinder_imp"] = lambda x, y, anims=None: CinderImp(x, y, animations=anims)
    enemy_factory["forge_warden"] = lambda x, y, anims=None: ForgeWarden(x, y, animations=anims)
    return enemy_factory
