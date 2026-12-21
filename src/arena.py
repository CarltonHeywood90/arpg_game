from pathlib import Path
from typing import Any
import pygame
from settings import (
    COLOR_DIRT,
    COLOR_DIRT_ALT,
    COLOR_DOOR,
    COLOR_STOCKADE,
    COLOR_STOCKADE_TOP,
    TILE_SIZE,
    TILES_DIR,
)

# '#' = solid wooden stockade wall
# '.' = walkable dirt ground
# '^' = floor spike hazard (safe while dashing)
# 'P' = player spawn point (walkable dirt underneath)
ARENA_LAYOUT = [
    "################",
    "#..............#",
    "#..............#",
    "#...##....##...#",
    "#..............#",
    "#.......P......#",
    "#..............#",
    "#...##....##...#",
    "#..............#",
    "#..............#",
    "#..............#",
    "################",
]


class Arena:
    def __init__(
        self,
        layout: list[str] = ARENA_LAYOUT,
        doors: list[dict[str, Any]] | None = None,
        relic: dict[str, Any] | None = None,
        name: str = "Training Arena",
    ):
        self.layout = layout
        self.name = name
        self.rows = len(layout)
        self.cols = len(layout[0]) if self.rows > 0 else 0
        self.width = self.cols * TILE_SIZE
        self.height = self.rows * TILE_SIZE

        self.solid_rects: list[pygame.Rect] = []
        self.spike_rects: list[pygame.Rect] = []
        self.door_triggers: list[dict[str, Any]] = []
        self.door_tiles: set[tuple[int, int]] = set()
        self.player_spawn: tuple[int, int] = (TILE_SIZE * 2, TILE_SIZE * 2)
        self.relic: dict[str, Any] | None = None

        self.dirt_tile = self._load_tile(TILES_DIR / "dirt.png")
        self.stockade_tile = self._load_tile(TILES_DIR / "stockade.png")

        self._build_map()
        self._build_doors(doors or [])
        if relic is not None:
            rc, rr = relic["tile"]
            rect = pygame.Rect(rc * TILE_SIZE + 8, rr * TILE_SIZE + 8, TILE_SIZE - 16, TILE_SIZE - 16)
            self.relic = {"id": relic["id"], "name": relic["name"], "rect": rect}

    def _load_tile(self, path: Path) -> pygame.Surface | None:
        if path.exists():
            img = pygame.image.load(path).convert_alpha()
            return pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
        return None

    def _build_map(self) -> None:
        self.solid_rects.clear()
        self.spike_rects.clear()
        for row_idx, row in enumerate(self.layout):
            for col_idx, cell in enumerate(row):
                x = col_idx * TILE_SIZE
                y = row_idx * TILE_SIZE

                if cell == "#":
                    self.solid_rects.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif cell == "^":
                    self.spike_rects.append(pygame.Rect(x + 6, y + 6, TILE_SIZE - 12, TILE_SIZE - 12))
                elif cell == "P":
                    self.player_spawn = (x, y)

    def _build_doors(self, doors: list[dict[str, Any]]) -> None:
        self.door_triggers.clear()
        self.door_tiles.clear()
        for door in doors:
            col, row = door["tile"]
            width_tiles = door.get("width", 1)
            height_tiles = door.get("height", 1)
            rect = pygame.Rect(
                col * TILE_SIZE,
                row * TILE_SIZE,
                width_tiles * TILE_SIZE,
                height_tiles * TILE_SIZE,
            )
            spawn = door.get("target_spawn", door.get("target_tile"))
            if spawn is None:
                continue
            spawn_col, spawn_row = spawn
            self.door_triggers.append(
                {
                    "rect": rect,
                    "target_room": door["target_room"],
                    "target_spawn": (spawn_col * TILE_SIZE, spawn_row * TILE_SIZE),
                }
            )
            for r in range(row, row + height_tiles):
                for c in range(col, col + width_tiles):
                    self.door_tiles.add((c, r))

    def _draw_spikes(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        base = rect.inflate(-6, -6)
        pygame.draw.rect(surface, (62, 54, 48), base, border_radius=4)
        for ox in (8, 20, 32):
            for oy in (14, 30):
                tip = (rect.x + ox + 4, rect.y + oy - 7)
                left = (rect.x + ox, rect.y + oy + 4)
                right = (rect.x + ox + 8, rect.y + oy + 4)
                pygame.draw.polygon(surface, (190, 196, 206), (tip, left, right))
                pygame.draw.polygon(surface, (52, 46, 44), (tip, left, right), width=1)

    def _draw_relic(self, surface: pygame.Surface, camera=None) -> None:
        if self.relic is None:
            return
        r = camera.apply_rect(self.relic["rect"]) if camera else self.relic["rect"]
        pygame.draw.rect(surface, (42, 30, 18), r.inflate(6, 6), border_radius=6)
        pygame.draw.rect(surface, (112, 208, 232), r, border_radius=5)
        pygame.draw.rect(surface, (230, 250, 255), r.inflate(-10, -10), border_radius=3)

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        ox = round(camera.offset.x) if camera else 0
        oy = round(camera.offset.y) if camera else 0
        view_w, view_h = surface.get_size()

        for row_idx, row in enumerate(self.layout):
            draw_y = row_idx * TILE_SIZE - oy
            if draw_y + TILE_SIZE < 0 or draw_y > view_h:
                continue

            for col_idx, cell in enumerate(row):
                draw_x = col_idx * TILE_SIZE - ox
                if draw_x + TILE_SIZE < 0 or draw_x > view_w:
                    continue

                rect = pygame.Rect(draw_x, draw_y, TILE_SIZE, TILE_SIZE)

                if self.dirt_tile:
                    surface.blit(self.dirt_tile, (draw_x, draw_y))
                else:
                    shade = COLOR_DIRT if (row_idx + col_idx) % 2 == 0 else COLOR_DIRT_ALT
                    pygame.draw.rect(surface, shade, rect)

                if (col_idx, row_idx) in self.door_tiles:
                    door_rect = rect.inflate(-8, -8)
                    pygame.draw.rect(surface, COLOR_DOOR, door_rect, border_radius=4)
                    pygame.draw.rect(
                        surface, COLOR_STOCKADE_TOP, door_rect, width=2, border_radius=4
                    )

                if cell == "^":
                    self._draw_spikes(surface, rect)
                elif cell == "#":
                    if self.stockade_tile:
                        surface.blit(self.stockade_tile, (draw_x, draw_y))
                    else:
                        pygame.draw.rect(surface, COLOR_STOCKADE, rect)
                        cap = pygame.Rect(draw_x + 4, draw_y + 4, TILE_SIZE - 8, 12)
                        pygame.draw.rect(surface, COLOR_STOCKADE_TOP, cap, border_radius=3)
                        pygame.draw.rect(surface, (45, 28, 16), rect, width=2)

        self._draw_relic(surface, camera=camera)
