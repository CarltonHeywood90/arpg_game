import pygame
from chakram import EmberChakram
from entity import Character
from physics import DIRECTION_VECTORS, move_and_collide
from settings import (
    COLOR_PLAYER,
    CHAKRAM_COOLDOWN,
    DASH_COOLDOWN,
    DASH_DURATION,
    DASH_SPEED,
    PARRY_COOLDOWN,
    PARRY_DURATION,
    PARRY_RADIUS,
    PLAYER_MAX_HP,
    PLAYER_SPEED,
    SPRITES_DIR,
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
            sprite_dir=SPRITES_DIR / "player",
            fallback_color=COLOR_PLAYER,
            outline_color=(25, 60, 35),
            max_hp=max_hp,
            extra_poses=THRUST_SEQUENCE,
        )
        self.thrust_timer = 0.0
        self.cooldown_timer = 0.0
        self.hit_targets: set[int] = set()

        # World 1 relic: Windstep Boots (dash)
        self.has_dash = False
        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.dash_dir = pygame.Vector2(0, 0)

        # World 2 relic: Aegis Buckler (parry & reflect)
        self.has_parry = False
        self.parry_timer = 0.0
        self.parry_cooldown_timer = 0.0

        # Ember Chakram (boomerang throw)
        self.has_chakram = False
        self.chakram_cooldown_timer = 0.0

    @property
    def is_dashing(self) -> bool:
        return self.dash_timer > 0

    @property
    def is_parrying(self) -> bool:
        return self.parry_timer > 0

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

    def start_dash(self) -> bool:
        """Start an invulnerable Windstep Boots dash if unlocked and off cooldown."""
        if (
            not self.is_alive
            or not self.has_dash
            or self.dash_timer > 0
            or self.dash_cooldown_timer > 0
            or self.thrust_timer > 0
            or self.parry_timer > 0
        ):
            return False

        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(0, 0)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction.x -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction.x += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            direction.y -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            direction.y += 1

        self.dash_dir = (
            direction.normalize()
            if direction.length_squared() > 0
            else DIRECTION_VECTORS[self.facing].copy()
        )
        self.dash_timer = DASH_DURATION
        self.dash_cooldown_timer = DASH_COOLDOWN
        self.invuln_timer = max(self.invuln_timer, DASH_DURATION + 0.05)
        return True

    def start_parry(self) -> bool:
        """Raise the Aegis Buckler to reflect projectiles and stagger melee foes."""
        if (
            not self.is_alive
            or not self.has_parry
            or self.parry_timer > 0
            or self.parry_cooldown_timer > 0
            or self.dash_timer > 0
        ):
            return False

        self.parry_timer = PARRY_DURATION
        self.parry_cooldown_timer = PARRY_COOLDOWN
        self.thrust_timer = 0.0
        self.is_moving = False
        return True

    def get_parry_rect(self) -> pygame.Rect | None:
        if not self.is_alive or not self.is_parrying:
            return None
        r = pygame.Rect(0, 0, PARRY_RADIUS * 2, PARRY_RADIUS * 2)
        r.center = self.rect.center
        return r

    def update(self, dt: float, solid_rects: list[pygame.Rect]) -> None:
        self._update_timers(dt)
        if self.thrust_timer > 0:
            self.thrust_timer = max(0.0, self.thrust_timer - dt)
        if self.cooldown_timer > 0:
            self.cooldown_timer = max(0.0, self.cooldown_timer - dt)
        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer = max(0.0, self.dash_cooldown_timer - dt)
        if self.parry_timer > 0:
            self.parry_timer = max(0.0, self.parry_timer - dt)
        if self.parry_cooldown_timer > 0:
            self.parry_cooldown_timer = max(0.0, self.parry_cooldown_timer - dt)
        if self.chakram_cooldown_timer > 0:
            self.chakram_cooldown_timer = max(0.0, self.chakram_cooldown_timer - dt)

        if not self.is_alive:
            self.is_moving = False
            self.dash_timer = 0.0
            self.parry_timer = 0.0
            self._update_animation(dt)
            return

        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            move_and_collide(self.rect, self.pos, self.dash_dir * DASH_SPEED, dt, solid_rects)
            self.is_moving = True
            self._update_animation(dt)
            return

        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(0, 0)

        # Lock movement while thrusting or parrying so both feel crisp and deliberate
        if self.thrust_timer <= 0 and not self.is_parrying:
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
        if not self.is_alive or self.is_dashing or self.is_parrying:
            return
        if self.thrust_timer <= 0 and self.cooldown_timer <= 0:
            self.thrust_timer = SWORD_ACTIVE_TIME
            self.cooldown_timer = SWORD_COOLDOWN
            self.hit_targets.clear()
            self.is_moving = False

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

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        if self.is_dashing:
            pygame.draw.ellipse(surface, (145, 224, 245), draw_rect.inflate(6, 6), width=2)
        elif self.invuln_timer > 0 and int(self.invuln_timer * 14) % 2 == 0:
            return
        super().draw(surface, camera=camera)
        if self.is_parrying:
            pygame.draw.circle(surface, (245, 214, 108), draw_rect.center, PARRY_RADIUS - 4, width=3)
            pygame.draw.circle(surface, (255, 245, 200), draw_rect.center, PARRY_RADIUS, width=1)

    def throw_chakram(self, active_chakram: EmberChakram | None) -> EmberChakram | None:
        """Throw the Ember Chakram if unlocked, off cooldown, and none is currently airborne."""
        if (
            not self.is_alive
            or not self.has_chakram
            or self.chakram_cooldown_timer > 0
            or active_chakram is not None
            or self.is_dashing
        ):
            return None
        self.chakram_cooldown_timer = CHAKRAM_COOLDOWN
        direction = DIRECTION_VECTORS[self.facing].copy()
        return EmberChakram(self.rect.center, direction)
