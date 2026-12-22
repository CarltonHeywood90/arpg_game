"""World 3: Ashen Forge enemies (paste into src/enemies.py).

Zero external PNGs required: reuses _tint_animations(base_anims, color) when
sprite sheets are available, with clean procedural Pygame pixel-art visuals.
"""

from __future__ import annotations

import math
import pygame

try:
    from enemy import Enemy
    from settings import (
        CINDER_IMP_AGGRO_RANGE,
        CINDER_IMP_DASH_COOLDOWN,
        CINDER_IMP_DASH_SPEED,
        CINDER_IMP_DASH_TIME,
        CINDER_IMP_HP,
        CINDER_IMP_SPEED,
        CINDER_IMP_TELEGRAPH_TIME,
        FORGE_ACCENT_COLOR,
        FORGE_EMBER_COLOR,
        FORGE_WARDEN_ATTACK_COOLDOWN,
        FORGE_WARDEN_BOLT_COUNT,
        FORGE_WARDEN_BOLT_DAMAGE,
        FORGE_WARDEN_BOLT_RADIUS,
        FORGE_WARDEN_BOLT_SPEED,
        FORGE_WARDEN_BOLT_SPREAD_DEG,
        FORGE_WARDEN_DASH_SPEED,
        FORGE_WARDEN_DASH_TIME,
        FORGE_WARDEN_HP,
        FORGE_WARDEN_SPEED,
        FORGE_WARDEN_TELEGRAPH_TIME,
    )
except ImportError:
    # Standalone syntax-check fallbacks; ignored inside src/
    class Enemy:  # type: ignore[no-redef]
        def __init__(self, x: int, y: int, animations=None, **kwargs):
            self.rect = pygame.Rect(x, y, 24, 24)
            self.pos = pygame.Vector2(x, y)
            self.hp = kwargs.get("max_hp", 2)
            self.max_hp = self.hp
            self.attack_cooldown_timer = 0.0
            self.is_moving = False
            self.facing = "down"
            self.animations = animations or {}

        @property
        def is_alive(self) -> bool:
            return self.hp > 0

        def move_with_collisions(self, dx: float, dy: float, solid_rects: list[pygame.Rect]) -> None:
            self.pos.x += dx
            self.rect.x = round(self.pos.x)
            for wall in solid_rects:
                if self.rect.colliderect(wall):
                    if dx > 0:
                        self.rect.right = wall.left
                    elif dx < 0:
                        self.rect.left = wall.right
                    self.pos.x = float(self.rect.x)
            self.pos.y += dy
            self.rect.y = round(self.pos.y)
            for wall in solid_rects:
                if self.rect.colliderect(wall):
                    if dy > 0:
                        self.rect.bottom = wall.top
                    elif dy < 0:
                        self.rect.top = wall.bottom
                    self.pos.y = float(self.rect.y)

    CINDER_IMP_HP = 2
    CINDER_IMP_SPEED = 96.0
    CINDER_IMP_DASH_SPEED = 245.0
    CINDER_IMP_DASH_TIME = 0.22
    CINDER_IMP_DASH_COOLDOWN = 1.35
    CINDER_IMP_TELEGRAPH_TIME = 0.30
    CINDER_IMP_AGGRO_RANGE = 230.0
    FORGE_ACCENT_COLOR = (255, 118, 42)
    FORGE_EMBER_COLOR = (255, 204, 88)
    FORGE_WARDEN_HP = 12
    FORGE_WARDEN_SPEED = 64.0
    FORGE_WARDEN_DASH_SPEED = 265.0
    FORGE_WARDEN_DASH_TIME = 0.36
    FORGE_WARDEN_TELEGRAPH_TIME = 0.55
    FORGE_WARDEN_ATTACK_COOLDOWN = 1.15
    FORGE_WARDEN_BOLT_SPEED = 185.0
    FORGE_WARDEN_BOLT_COUNT = 5
    FORGE_WARDEN_BOLT_SPREAD_DEG = 56.0
    FORGE_WARDEN_BOLT_RADIUS = 6
    FORGE_WARDEN_BOLT_DAMAGE = 1


def _safe_tint_animations(animations: dict | None, tint: tuple[int, int, int]) -> dict:
    """Reuse existing _tint_animations if present in src/enemies.py."""
    existing = globals().get("_tint_animations")
    if animations and callable(existing):
        return existing(animations, tint)
    if not animations:
        return {}
    tinted: dict = {}
    for key, frames in animations.items():
        new_frames = []
        for frame in frames:
            surf = frame.copy()
            surf.fill((*tint, 0), special_flags=pygame.BLEND_RGB_MULT)
            new_frames.append(surf)
        tinted[key] = new_frames
    return tinted


class EmberBolt:
    """Parryable bolt fired in a fan by ForgeWarden.

    Compatible with existing Aegis Buckler reflection logic: exposes rect,
    velocity, radius, damage, from_player, is_alive, and reflect().
    """

    def __init__(
        self,
        center: tuple[int, int],
        velocity: pygame.Vector2,
        damage: int = FORGE_WARDEN_BOLT_DAMAGE,
        radius: int = FORGE_WARDEN_BOLT_RADIUS,
    ) -> None:
        self.pos = pygame.Vector2(center)
        self.velocity = pygame.Vector2(velocity)
        self.damage = damage
        self.radius = radius
        self.from_player = False
        self.alive = True
        self.rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        self.age = 0.0

    @property
    def is_alive(self) -> bool:
        return self.alive

    def reflect(self, new_dir: pygame.Vector2 | None = None) -> None:
        """Flip ownership to the player on a timed Aegis Buckler parry."""
        speed = max(self.velocity.length(), FORGE_WARDEN_BOLT_SPEED) * 1.25
        if new_dir is not None and new_dir.length_squared() > 0:
            self.velocity = new_dir.normalize() * speed
        else:
            self.velocity = -self.velocity * 1.25
        self.from_player = True

    def update(self, dt: float, solid_rects: list[pygame.Rect]) -> None:
        if not self.alive:
            return
        self.age += dt
        self.pos += self.velocity * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if self.age > 3.5 or any(self.rect.colliderect(w) for w in solid_rects):
            self.alive = False

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.alive:
            return
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        cx, cy = draw_rect.center
        outer = (104, 224, 255) if self.from_player else FORGE_ACCENT_COLOR
        inner = (232, 252, 255) if self.from_player else FORGE_EMBER_COLOR
        pygame.draw.circle(surface, outer, (cx, cy), self.radius + 2)
        pygame.draw.circle(surface, inner, (cx, cy), max(2, self.radius - 2))


class CinderImp(Enemy):
    """Fast Ashen Forge skirmisher that hops/dashes in short bursts (parry-stunnable)."""

    def __init__(self, x: int, y: int, animations: dict | None = None, **kwargs) -> None:
        tinted = _safe_tint_animations(animations, (255, 118, 68))
        super().__init__(x, y, animations=tinted, max_hp=kwargs.get("max_hp", CINDER_IMP_HP))
        self.state = "idle"  # "idle" | "telegraph" | "dash" | "stunned"
        self.state_timer = 0.0
        self.dash_cooldown = 0.45
        self.dash_dir = pygame.Vector2(0, 1)
        self.hop_phase = 0.0

    def stun(self, duration: float = 0.0) -> None:
        super().stun(duration)
        self.state = "stunned"
        self.state_timer = max(self.state_timer, duration)
        self.dash_cooldown = max(self.dash_cooldown, duration + 0.35)

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list | None = None,
    ) -> None:
        if not self.is_alive:
            return

        self.hop_phase = (self.hop_phase + 11.0 * dt) % math.tau
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)

        to_player = pygame.Vector2(
            player_rect.centerx - self.rect.centerx,
            player_rect.centery - self.rect.centery,
        )
        dist = to_player.length()

        if self.state == "stunned":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "idle"
            return

        if self.state == "telegraph":
            self.state_timer -= dt
            if to_player.length_squared() > 0:
                self.dash_dir = to_player.normalize()
            if self.state_timer <= 0:
                self.state = "dash"
                self.state_timer = CINDER_IMP_DASH_TIME
            return

        if self.state == "dash":
            self.state_timer -= dt
            step = self.dash_dir * CINDER_IMP_DASH_SPEED * dt
            self.move_with_collisions(step.x, step.y, solid_rects)
            if self.state_timer <= 0:
                self.state = "idle"
                self.dash_cooldown = CINDER_IMP_DASH_COOLDOWN
            return

        # Idle / skirmish hop approach
        if dist <= CINDER_IMP_AGGRO_RANGE and dist > 0:
            direction = to_player / dist
            if self.dash_cooldown <= 0 and dist <= 145.0:
                self.dash_dir = direction
                self.state = "telegraph"
                self.state_timer = CINDER_IMP_TELEGRAPH_TIME
                return
            step = direction * CINDER_IMP_SPEED * dt
            self.move_with_collisions(step.x, step.y, solid_rects)
            self.is_moving = True
        else:
            self.is_moving = False

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.is_alive:
            return
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        hop_y = -abs(int(math.sin(self.hop_phase) * 3)) if self.is_moving else 0
        cx, cy = draw_rect.centerx, draw_rect.centery + hop_y

        # Ground shadow
        shadow = pygame.Rect(draw_rect.centerx - 9, draw_rect.bottom - 5, 18, 6)
        pygame.draw.ellipse(surface, (28, 18, 18), shadow)

        # Telegraph halo before dash burst
        if self.state == "telegraph":
            pygame.draw.circle(surface, FORGE_EMBER_COLOR, (cx, cy), 14, width=2)

        body_color = (255, 224, 128) if self.state == "stunned" else (214, 72, 38)
        trim_color = (255, 178, 72) if self.state != "stunned" else (120, 88, 60)

        # Procedural 16-bit imp body + horns + glowing eyes
        pygame.draw.rect(surface, body_color, (cx - 8, cy - 8, 16, 16), border_radius=4)
        pygame.draw.rect(surface, trim_color, (cx - 8, cy - 8, 16, 16), width=2, border_radius=4)
        # Horns
        pygame.draw.polygon(surface, (62, 32, 30), [(cx - 7, cy - 7), (cx - 10, cy - 13), (cx - 3, cy - 9)])
        pygame.draw.polygon(surface, (62, 32, 30), [(cx + 7, cy - 7), (cx + 10, cy - 13), (cx + 3, cy - 9)])
        # Eyes
        eye_color = (255, 248, 200) if self.state != "stunned" else (90, 54, 44)
        pygame.draw.rect(surface, eye_color, (cx - 5, cy - 3, 3, 3))
        pygame.draw.rect(surface, eye_color, (cx + 2, cy - 3, 3, 3))


class ForgeWarden(Enemy):
    """World 3 boss: armored fire knight alternating slam-dashes and ember-bolt fans."""

    is_boss = True

    def __init__(self, x: int, y: int, animations: dict | None = None, **kwargs) -> None:
        tinted = _safe_tint_animations(animations, (186, 84, 62))
        super().__init__(x, y, animations=tinted, max_hp=kwargs.get("max_hp", FORGE_WARDEN_HP))
        self.rect.width = 36
        self.rect.height = 38
        self.rect.topleft = (x, y)
        self.pos = pygame.Vector2(x, y)

        self.state = "chase"  # "chase" | "telegraph_dash" | "dash" | "telegraph_fan" | "stunned"
        self.state_timer = 0.0
        self.attack_cooldown = 0.85
        self.next_pattern = "dash"  # alternates "dash" <-> "fan"
        self.dash_dir = pygame.Vector2(0, 1)
        self.pending_bolts: list[EmberBolt] = []
        self.pulse = 0.0

    def stun(self, duration: float = 0.0) -> None:
        super().stun(duration)
        self.state = "stunned"
        self.state_timer = max(self.state_timer, duration * 0.75)
        self.attack_cooldown = max(self.attack_cooldown, duration + 0.45)

    def drain_spawned_projectiles(self) -> list[EmberBolt]:
        """Return and clear any ember bolts queued this frame."""
        if not self.pending_bolts:
            return []
        spawned = self.pending_bolts
        self.pending_bolts = []
        return spawned

    def _spawn_ember_fan(self, target: pygame.Vector2) -> None:
        base_angle = math.atan2(target.y, target.x) if target.length_squared() > 0 else math.pi / 2
        count = max(1, FORGE_WARDEN_BOLT_COUNT)
        spread_rad = math.radians(FORGE_WARDEN_BOLT_SPREAD_DEG)
        start = base_angle - spread_rad / 2.0
        step = spread_rad / max(1, count - 1) if count > 1 else 0.0
        for i in range(count):
            ang = start + i * step
            vel = pygame.Vector2(math.cos(ang), math.sin(ang)) * FORGE_WARDEN_BOLT_SPEED
            self.pending_bolts.append(EmberBolt(self.rect.center, vel))

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list | None = None,
    ) -> None:
        if not self.is_alive:
            return

        self.pulse = (self.pulse + 4.5 * dt) % math.tau
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)

        to_player = pygame.Vector2(
            player_rect.centerx - self.rect.centerx,
            player_rect.centery - self.rect.centery,
        )
        dist = to_player.length()

        if self.state == "stunned":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "chase"
            return

        if self.state == "telegraph_dash":
            self.state_timer -= dt
            if dist > 0:
                self.dash_dir = to_player / dist
            if self.state_timer <= 0:
                self.state = "dash"
                self.state_timer = FORGE_WARDEN_DASH_TIME
            return

        if self.state == "dash":
            self.state_timer -= dt
            step = self.dash_dir * FORGE_WARDEN_DASH_SPEED * dt
            self.move_with_collisions(step.x, step.y, solid_rects)
            if self.state_timer <= 0:
                self.state = "chase"
                self.attack_cooldown = FORGE_WARDEN_ATTACK_COOLDOWN
                self.next_pattern = "fan"
            return

        if self.state == "telegraph_fan":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._spawn_ember_fan(to_player)
                if projectiles is not None:
                    projectiles.extend(self.drain_spawned_projectiles())
                self.state = "chase"
                self.attack_cooldown = FORGE_WARDEN_ATTACK_COOLDOWN
                self.next_pattern = "dash"
            return

        # Chase & trigger alternating attack pattern
        if dist > 0:
            step = (to_player / dist) * FORGE_WARDEN_SPEED * dt
            self.move_with_collisions(step.x, step.y, solid_rects)
            self.is_moving = True

        if self.attack_cooldown <= 0:
            if self.next_pattern == "dash":
                self.state = "telegraph_dash"
                self.state_timer = FORGE_WARDEN_TELEGRAPH_TIME
            else:
                self.state = "telegraph_fan"
                self.state_timer = FORGE_WARDEN_TELEGRAPH_TIME * 0.85

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.is_alive:
            return
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        cx, cy = draw_rect.centerx, draw_rect.centery

        # Ground shadow
        shadow = pygame.Rect(cx - 18, draw_rect.bottom - 7, 36, 10)
        pygame.draw.ellipse(surface, (24, 14, 14), shadow)

        # Telegraph rings / sweep line
        if self.state == "telegraph_dash":
            end = (cx + round(self.dash_dir.x * 46), cy + round(self.dash_dir.y * 46))
            pygame.draw.line(surface, FORGE_ACCENT_COLOR, (cx, cy), end, 4)
            pygame.draw.circle(surface, FORGE_EMBER_COLOR, (cx, cy), 24, width=2)
        elif self.state == "telegraph_fan":
            r = 22 + round(math.sin(self.pulse * 3) * 3)
            pygame.draw.circle(surface, FORGE_ACCENT_COLOR, (cx, cy), r, width=2)

        armor = (255, 224, 138) if self.state == "stunned" else (78, 56, 58)
        plate = (196, 78, 36) if self.state != "stunned" else (120, 88, 60)
        visor = FORGE_EMBER_COLOR if self.state != "stunned" else (60, 44, 40)

        # Heavy armored knight body + pauldrons + crested helm
        pygame.draw.rect(surface, armor, (cx - 16, cy - 12, 32, 28), border_radius=5)
        pygame.draw.rect(surface, plate, (cx - 18, cy - 10, 8, 14), border_radius=3)
        pygame.draw.rect(surface, plate, (cx + 10, cy - 10, 8, 14), border_radius=3)
        pygame.draw.rect(surface, (112, 78, 72), (cx - 11, cy - 22, 22, 14), border_radius=4)
        # Glowing visor slit & furnace crest
        pygame.draw.rect(surface, visor, (cx - 7, cy - 16, 14, 4))
        pygame.draw.polygon(surface, FORGE_ACCENT_COLOR, [(cx - 5, cy - 22), (cx, cy - 30), (cx + 5, cy - 22)])

        # Mini boss HP bar directly above head
        bar_w = 40
        bar_h = 5
        bx = cx - bar_w // 2
        by = cy - 37
        ratio = max(0.0, min(1.0, self.hp / max(1, self.max_hp)))
        pygame.draw.rect(surface, (28, 18, 18), (bx - 1, by - 1, bar_w + 2, bar_h + 2))
        pygame.draw.rect(surface, FORGE_ACCENT_COLOR, (bx, by, round(bar_w * ratio), bar_h))
