import math
import pygame
from settings import HEALTH_DROP_AMOUNT, HEALTH_DROP_LIFETIME

# Crisp 7x6 pixel-art heart pattern (2px scale -> 14x12 sprite)
_HEART_PATTERN = (
    ".OO.OO.",
    "ORRORRO",
    "ORWRRRO",
    "ORRRRRO",
    ".ORRRO.",
    "..ORO..",
)
_HEART_COLORS = {
    "O": (42, 18, 18),     # dark outline
    "R": (218, 56, 52),    # ruby fill
    "W": (255, 212, 200),  # specular highlight
}
_PIXEL_SCALE = 2


class HealthPickup:
    """Classic 16-bit heart drop that restores HP on player overlap."""

    def __init__(
        self,
        center: tuple[int, int],
        amount: int = HEALTH_DROP_AMOUNT,
        lifetime: float = HEALTH_DROP_LIFETIME,
    ):
        self.amount = amount
        self.remaining = lifetime
        self.age = 0.0
        self.collected = False
        self.rect = pygame.Rect(0, 0, 14, 12)
        self.rect.center = center

    @property
    def is_alive(self) -> bool:
        return not self.collected and self.remaining > 0

    def update(self, dt: float) -> None:
        self.age += dt
        if self.remaining > 0:
            self.remaining = max(0.0, self.remaining - dt)

    def try_collect(self, player) -> bool:
        """Restore player HP if alive, missing health, and overlapping pickup."""
        if not self.is_alive or not player.is_alive or player.hp >= player.max_hp:
            return False
        if not self.rect.colliderect(player.rect):
            return False

        player.hp = min(player.max_hp, player.hp + self.amount)
        self.collected = True
        return True

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.is_alive:
            return
        # Gentle blink in the final 2 seconds before despawning
        if self.remaining <= 2.0 and int(self.remaining * 10) % 2 == 0:
            return

        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        bob_y = round(math.sin(self.age * 5.0) * 2.5)
        origin_x = draw_rect.x
        origin_y = draw_rect.y + bob_y

        # Subtle ground shadow directly under the bobbing heart
        shadow = pygame.Rect(draw_rect.x + 2, draw_rect.bottom + 1, 10, 3)
        pygame.draw.ellipse(surface, (48, 34, 24), shadow)

        for row_idx, row in enumerate(_HEART_PATTERN):
            for col_idx, ch in enumerate(row):
                color = _HEART_COLORS.get(ch)
                if color is None:
                    continue
                px = pygame.Rect(
                    origin_x + col_idx * _PIXEL_SCALE,
                    origin_y + row_idx * _PIXEL_SCALE,
                    _PIXEL_SCALE,
                    _PIXEL_SCALE,
                )
                pygame.draw.rect(surface, color, px)
