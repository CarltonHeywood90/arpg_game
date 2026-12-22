"""Additive Ember Chakram brazier puzzle hook (safe for World 1 & 2 rooms)."""

from __future__ import annotations

import math
import pygame

try:
    from settings import (
        BRAZIER_LIT_INNER,
        BRAZIER_LIT_OUTER,
        BRAZIER_RADIUS,
        BRAZIER_UNLIT_COLOR,
    )
except ImportError:
    BRAZIER_RADIUS = 10
    BRAZIER_UNLIT_COLOR = (74, 62, 60)
    BRAZIER_LIT_OUTER = (255, 108, 36)
    BRAZIER_LIT_INNER = (255, 224, 112)


class Brazier:
    """Tile-anchored brazier that lights when struck by the Ember Chakram."""

    def __init__(self, tile_x: int, tile_y: int, tile_size: int = 32, lit: bool = False) -> None:
        self.tile = (tile_x, tile_y)
        self.lit = lit
        cx = tile_x * tile_size + tile_size // 2
        cy = tile_y * tile_size + tile_size // 2
        r = BRAZIER_RADIUS
        self.rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)

    def light(self) -> bool:
        if self.lit:
            return False
        self.lit = True
        return True

    def draw(self, surface: pygame.Surface, camera=None, time_sec: float = 0.0) -> None:
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        cx, cy = draw_rect.center

        # Iron pedestal bowl
        pygame.draw.circle(surface, BRAZIER_UNLIT_COLOR, (cx, cy + 2), BRAZIER_RADIUS)
        pygame.draw.circle(surface, (42, 32, 32), (cx, cy + 2), BRAZIER_RADIUS, width=2)
        if self.lit:
            flicker = round(math.sin(time_sec * 11.0 + self.tile[0]) * 2)
            pygame.draw.circle(surface, BRAZIER_LIT_OUTER, (cx, cy - 2), BRAZIER_RADIUS - 1 + (flicker // 2))
            pygame.draw.circle(surface, BRAZIER_LIT_INNER, (cx, cy - 4), max(3, BRAZIER_RADIUS - 5))
        else:
            pygame.draw.circle(surface, (36, 28, 28), (cx, cy), 4)


def load_braziers(room_data: dict, tile_size: int = 32) -> list[Brazier]:
    """Build Braziers from optional room_data['braziers'] = [[x, y], ...]."""
    raw = room_data.get("braziers", [])
    return [Brazier(int(tx), int(ty), tile_size=tile_size) for tx, ty in raw]


def update_braziers(braziers: list[Brazier], active_chakram) -> bool:
    """Light any unlit brazier hit by active_chakram. Returns True if all are lit."""
    if not braziers:
        return True
    if active_chakram is not None and getattr(active_chakram, "is_alive", False):
        for brazier in braziers:
            if not brazier.lit and active_chakram.rect.colliderect(brazier.rect):
                brazier.light()
    return all(b.lit for b in braziers)
