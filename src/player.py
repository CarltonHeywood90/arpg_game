import pygame
from entity import Character
from physics import DIRECTION_VECTORS
from settings import (
    COLOR_PLAYER,
    PLAYER_MAX_HP,
    PLAYER_SPEED,
    SWORD_ACTIVE_TIME,
    SWORD_COOLDOWN,
    SWORD_REACH,
    SWORD_THICKNESS,
)

THRUST_SEQUENCE = ("thrust1", "thrust2", "thrust3")


class Player(Character):
    def __init__(self, x: int, y: int, max_hp: int = PLAYER_MAX_HP):
        super().__init__(
            x=x,
            y=y,
            speed=PLAYER_SPEED,
            sprite_dir="assets/sprites/player",
            fallback_color=COLOR_PLAYER,
            outline_color=(25, 60, 35),
            max_hp=max_hp,
            extra_poses=THRUST_SEQUENCE,
        )
        self.thrust_timer = 0.0
        self.cooldown_timer = 0.0
        self.hit_targets: set[int] = set()

    def _get_current_sprite(self) -> pygame.Surface | None:
        dir_frames = self.animations.get(self.facing, {})
        if not dir_frames:
            return None

        if self.thrust_timer > 0 and SWORD_ACTIVE_TIME > 0:
            progress = 1.0 - (self.thrust_timer / SWORD_ACTIVE_TIME)
            thrust_idx = min(
                len(THRUST_SEQUENCE) - 1,
                max(0, int(progress * len(THRUST_SEQUENCE))),
            )
            pose = THRUST_SEQUENCE[thrust_idx]
            return dir_frames.get(pose) or dir_frames.get("idle")

        return super()._get_current_sprite()

    def update(self, dt: float, solid_rects: list[pygame.Rect]) -> None:
        self._update_timers(dt)
        if self.thrust_timer > 0:
            self.thrust_timer = max(0.0, self.thrust_timer - dt)
        if self.cooldown_timer > 0:
            self.cooldown_timer = max(0.0, self.cooldown_timer - dt)

        if not self.is_alive:
            self.is_moving = False
            self._update_animation(dt)
            return

        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(0, 0)

        # Lock movement while thrusting so the lunge/thrust feels deliberate
        if self.thrust_timer <= 0:
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                direction.x -= 1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                direction.x += 1
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                direction.y -= 1
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                direction.y += 1

        self._move_with_facing(direction, dt, solid_rects)
        self._update_animation(dt)

    def start_thrust(self) -> None:
        if not self.is_alive:
            return
        if self.thrust_timer <= 0 and self.cooldown_timer <= 0:
            self.thrust_timer = SWORD_ACTIVE_TIME
            self.cooldown_timer = SWORD_COOLDOWN
            self.hit_targets.clear()
            self.is_moving = False
            print(
                f"[THRUST START] facing={self.facing}, "
                f"active={self.thrust_timer:.2f}s, cd={self.cooldown_timer:.2f}s"
            )
        else:
            print(
                f"[THRUST BLOCKED] thrust_timer={self.thrust_timer:.2f}, "
                f"cooldown_timer={self.cooldown_timer:.2f}"
            )

    def get_sword_hitbox(self) -> pygame.Rect | None:
        if not self.is_alive or self.thrust_timer <= 0 or SWORD_ACTIVE_TIME <= 0:
            return None
        progress = 1.0 - (self.thrust_timer / SWORD_ACTIVE_TIME)
        if not (0.25 <= progress <= 0.78):
            return None

        forward = DIRECTION_VECTORS[self.facing]
        is_horizontal = forward.x != 0
        width = SWORD_REACH if is_horizontal else SWORD_THICKNESS
        height = SWORD_THICKNESS if is_horizontal else SWORD_REACH

        hitbox = pygame.Rect(0, 0, width, height)
        hitbox.center = (
            round(self.rect.centerx + forward.x * (self.rect.width + width) / 2),
            round(self.rect.centery + forward.y * (self.rect.height + height) / 2),
        )
        return hitbox

    def draw(self, surface: pygame.Surface) -> None:
        # Subtle classic 16-bit invulnerability blink while hurt
        if self.invuln_timer > 0 and int(self.invuln_timer * 14) % 2 == 0:
            return
        super().draw(surface)
