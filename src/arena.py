from pathlib import Path
import pygame
from settings import (
    TILE_SIZE,
    COLOR_DIRT,
    COLOR_DIRT_ALT,
    COLOR_STOCKADE,
    COLOR_STOCKADE_TOP,
)

# '#' = solid wooden stockade wall
# '.' = walkable dirt ground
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
    def __init__(self, layout: list[str] = ARENA_LAYOUT):
        self.layout = layout
        self.rows = len(layout)
        self.cols = len(layout[0]) if self.rows > 0 else 0

        self.solid_rects: list[pygame.Rect] = []
        self.player_spawn: tuple[int, int] = (TILE_SIZE * 2, TILE_SIZE * 2)

        self.dirt_tile = self._load_tile("assets/tiles/dirt.png")
        self.stockade_tile = self._load_tile("assets/tiles/stockade.png")

        self._build_map()

    def _load_tile(self, relative_path: str) -> pygame.Surface | None:
        path = Path(relative_path)
        if path.exists():
            img = pygame.image.load(path).convert_alpha()
            return pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
        return None

    def _build_map(self) -> None:
        self.solid_rects.clear()
        for row_idx, row in enumerate(self.layout):
            for col_idx, cell in enumerate(row):
                x = col_idx * TILE_SIZE
                y = row_idx * TILE_SIZE

                if cell == "#":
                    self.solid_rects.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif cell == "P":
                    self.player_spawn = (x, y)

    def draw(self, surface: pygame.Surface) -> None:
        for row_idx, row in enumerate(self.layout):
            for col_idx, cell in enumerate(row):
                x = col_idx * TILE_SIZE
                y = row_idx * TILE_SIZE
                rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)

                # Always draw dirt ground first
                if self.dirt_tile:
                    surface.blit(self.dirt_tile, (x, y))
                else:
                    # Subtle checkerboard shading so movement is easy to judge
                    shade = COLOR_DIRT if (row_idx + col_idx) % 2 == 0 else COLOR_DIRT_ALT
                    pygame.draw.rect(surface, shade, rect)

                # Draw stockade wall on top if solid
                if cell == "#":
                    if self.stockade_tile:
                        surface.blit(self.stockade_tile, (x, y))
                    else:
                        pygame.draw.rect(surface, COLOR_STOCKADE, rect)
                        # Simple wooden post highlight on the top edge
                        cap = pygame.Rect(x + 4, y + 4, TILE_SIZE - 8, 12)
                        pygame.draw.rect(surface, COLOR_STOCKADE_TOP, cap, border_radius=3)
                        pygame.draw.rect(surface, (45, 28, 16), rect, width=2)