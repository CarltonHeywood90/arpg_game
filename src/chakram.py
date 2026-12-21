import math
import pygame
from settings import (
    CHAKRAM_DAMAGE,
    CHAKRAM_MAX_RANGE,
    CHAKRAM_RADIUS,
    CHAKRAM_RETURN_SPEED,
    CHAKRAM_SPEED,
)


class EmberChakram:
    """Spinning boomerang relic projectile that hits on both outbound and return trips."""

    def __init__(self, center: tuple[int, int], direction: pygame.Vector2):
        self.pos = pygame.Vector2(center)
        self.direction = direction.normalize() if direction.length_squared() > 0 else pygame.Vector2(0, 1)
        self.velocity = self.direction * CHAKRAM_SPEED
        self.radius = CHAKRAM_RADIUS
        self.damage = CHAKRAM_DAMAGE
        self.rect = pygame.Rect(0, 0, self.radius * 2, self.radius * 2)
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        self.state = "out"  # "out" | "return"
        self.distance_traveled = 0.0
        self.spin_angle = 0.0
        self.alive = True
        self.hit_out: set[int] = set()
        self.hit_return: set[int] = set()

    @property
    def is_alive(self) -> bool:
        return self.alive

    @property
    def hit_set(self) -> set[int]:
        return self.hit_out if self.state == "out" else self.hit_return

    def update(self, dt: float, player_rect: pygame.Rect, solid_rects: list[pygame.Rect]) -> None:
        if not self.alive:
            return

        self.spin_angle = (self.spin_angle + 18.0 * dt) % (math.tau)

        if self.state == "out":
            step = self.direction * CHAKRAM_SPEED * dt
            self.pos += step
            self.distance_traveled += step.length()
            self.velocity = self.direction * CHAKRAM_SPEED
            self.rect.center = (round(self.pos.x), round(self.pos.y))

            hit_wall = any(self.rect.colliderect(wall) for wall in solid_rects)
            if hit_wall or self.distance_traveled >= CHAKRAM_MAX_RANGE:
                self.state = "return"
        else:
            to_player = pygame.Vector2(
                player_rect.centerx - self.pos.x,
                player_rect.centery - self.pos.y,
            )
            dist = to_player.length()
            if dist <= max(14.0, CHAKRAM_RETURN_SPEED * dt):
                self.alive = False
                return
            self.direction = to_player / dist
            self.velocity = self.direction * CHAKRAM_RETURN_SPEED
            self.pos += self.velocity * dt
            self.rect.center = (round(self.pos.x), round(self.pos.y))

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.alive:
            return
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        cx, cy = draw_rect.center

        # Soft outer ember glow
        pygame.draw.circle(surface, (255, 118, 42), (cx, cy), self.radius + 3, width=2)
        # Main spinning ring
        pygame.draw.circle(surface, (255, 204, 88), (cx, cy), self.radius, width=3)
        # Inner rotating cross-spokes so the spin reads clearly
        for i in range(4):
            angle = self.spin_angle + i * (math.pi / 2)
            ex = cx + math.cos(angle) * (self.radius + 1)
            ey = cy + math.sin(angle) * (self.radius + 1)
            pygame.draw.line(surface, (255, 244, 190), (cx, cy), (round(ex), round(ey)), 2)
