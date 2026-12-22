import pygame

DIRECTIONS = ("front", "back", "left", "right")

DIRECTION_VECTORS: dict[str, pygame.Vector2] = {
    "right": pygame.Vector2(1, 0),
    "left": pygame.Vector2(-1, 0),
    "front": pygame.Vector2(0, 1),
    "back": pygame.Vector2(0, -1),
}


def vector_to_facing(direction: pygame.Vector2, current_facing: str) -> str:
    """Return the cardinal facing name matching direction, keeping current_facing if zero."""
    if direction.length_squared() == 0:
        return current_facing
    if abs(direction.x) >= abs(direction.y):
        return "left" if direction.x < 0 else "right"
    return "back" if direction.y < 0 else "front"


def move_and_collide(
    rect: pygame.Rect,
    pos: pygame.Vector2,
    velocity: pygame.Vector2,
    dt: float,
    solid_rects: list[pygame.Rect],
) -> None:
    """Move rect and pos in place by velocity * dt with axis-separated AABB collision."""
    pos.x += velocity.x * dt
    rect.x = round(pos.x)
    for wall in solid_rects:
        if rect.colliderect(wall):
            if velocity.x > 0:
                rect.right = wall.left
            elif velocity.x < 0:
                rect.left = wall.right
            pos.x = rect.x

    pos.y += velocity.y * dt
    rect.y = round(pos.y)
    for wall in solid_rects:
        if rect.colliderect(wall):
            if velocity.y > 0:
                rect.bottom = wall.top
            elif velocity.y < 0:
                rect.top = wall.bottom
            pos.y = rect.y
