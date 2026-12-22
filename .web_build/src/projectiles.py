import pygame
from settings import ORB_DAMAGE, ORB_SPEED


class Projectile:
    """Lightweight enemy/player orb that despawns on wall hit or lifetime end."""

    def __init__(
        self,
        center: tuple[int, int],
        direction: pygame.Vector2,
        speed: float = ORB_SPEED,
        damage: int = ORB_DAMAGE,
        radius: int = 7,
        lifetime: float = 3.5,
        color: tuple[int, int, int] = (232, 92, 68),
        owner: str = "enemy",
    ):
        self.pos = pygame.Vector2(center)
        self.velocity = (
            direction.normalize() * speed
            if direction.length_squared() > 0
            else pygame.Vector2(speed, 0)
        )
        self.damage = damage
        self.radius = radius
        self.remaining = lifetime
        self.color = color
        self.owner = owner
        self.alive = True
        self.rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        self.rect.center = center

    @property
    def is_alive(self) -> bool:
        return self.alive and self.remaining > 0

    def update(self, dt: float, solid_rects: list[pygame.Rect]) -> None:
        if not self.is_alive:
            return
        self.remaining = max(0.0, self.remaining - dt)
        self.pos += self.velocity * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        for wall in solid_rects:
            if self.rect.colliderect(wall):
                self.alive = False
                return

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.is_alive:
            return
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        cx, cy = draw_rect.center
        pygame.draw.circle(surface, (42, 18, 18), (cx, cy), self.radius + 2)
        pygame.draw.circle(surface, self.color, (cx, cy), self.radius)
        pygame.draw.circle(surface, (255, 224, 180), (cx - 2, cy - 2), max(2, self.radius // 3))
