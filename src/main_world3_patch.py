"""Minimal World 3 integration hooks for src/main.py.

Copy the three small sections into your room loader, update loop, and draw loop.
"""

from __future__ import annotations

import pygame

VICTORY_BANNER_TEXT = "VICTORY! THE ASHEN FORGE IS RECLAIMED"


def is_north_door_unlocked(room_data: dict, braziers: list) -> bool:
    """Check whether a brazier-sealed north door can be entered."""
    if room_data.get("north_sealed_by") == "braziers":
        return all(b.lit for b in braziers)
    return True


def handle_forge_warden_defeat(enemies: list, victory_flag: bool) -> tuple[bool, str | None]:
    """Return (new_victory_flag, optional_toast) once ForgeWarden falls."""
    if victory_flag:
        return True, None
    for enemy in enemies:
        if getattr(enemy, "is_boss", False) and not enemy.is_alive:
            return True, VICTORY_BANNER_TEXT
    return False, None


def draw_victory_banner(surface: pygame.Surface, font: pygame.font.Font, victory_flag: bool) -> None:
    """Draw a compact crown/victory banner when ForgeWarden is defeated."""
    if not victory_flag:
        return
    w, h = surface.get_size()
    banner = pygame.Rect(w // 2 - 220, 28, 440, 44)
    pygame.draw.rect(surface, (42, 24, 22), banner, border_radius=6)
    pygame.draw.rect(surface, (255, 204, 88), banner, width=2, border_radius=6)
    text = font.render(VICTORY_BANNER_TEXT, True, (255, 232, 160))
    surface.blit(text, text.get_rect(center=banner.center))
