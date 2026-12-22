import pygame
from settings import CAMERA_LERP_SPEED, SCREEN_HEIGHT, SCREEN_WIDTH


class Camera:
    """Smoothly follows a target rect, clamped to the current room bounds."""

    def __init__(self, width: int = SCREEN_WIDTH, height: int = SCREEN_HEIGHT):
        self.width = width
        self.height = height
        self.offset = pygame.Vector2(0.0, 0.0)

    def _clamped_target(
        self,
        target_rect: pygame.Rect,
        world_width: int,
        world_height: int,
    ) -> pygame.Vector2:
        if world_width <= self.width:
            tx = -(self.width - world_width) / 2.0
        else:
            tx = max(0.0, min(target_rect.centerx - self.width / 2.0, world_width - self.width))

        if world_height <= self.height:
            ty = -(self.height - world_height) / 2.0
        else:
            ty = max(0.0, min(target_rect.centery - self.height / 2.0, world_height - self.height))

        return pygame.Vector2(tx, ty)

    def snap_to(
        self,
        target_rect: pygame.Rect,
        world_width: int,
        world_height: int,
    ) -> None:
        self.offset = self._clamped_target(target_rect, world_width, world_height)

    def update(
        self,
        target_rect: pygame.Rect,
        world_width: int,
        world_height: int,
        dt: float,
    ) -> None:
        desired = self._clamped_target(target_rect, world_width, world_height)
        blend = min(1.0, CAMERA_LERP_SPEED * dt)
        self.offset.x += (desired.x - self.offset.x) * blend
        self.offset.y += (desired.y - self.offset.y) * blend

    def apply_pos(self, x: float, y: float) -> tuple[int, int]:
        return (round(x - self.offset.x), round(y - self.offset.y))

    def apply_rect(self, rect: pygame.Rect) -> pygame.Rect:
        return rect.move(-round(self.offset.x), -round(self.offset.y))
