import math
import pygame
from enemy import Enemy
from physics import DIRECTION_VECTORS, move_and_collide, vector_to_facing
from projectiles import Projectile
from settings import (
    CINDER_IMP_AGGRO_RANGE,
    CINDER_IMP_DASH_COOLDOWN,
    CINDER_IMP_DASH_SPEED,
    CINDER_IMP_DASH_TIME,
    CINDER_IMP_HP,
    CINDER_IMP_SPEED,
    CINDER_IMP_TELEGRAPH_TIME,
    CHARGER_SPEED,
    CHARGER_STUN_TIME,
    CHARGER_TELEGRAPH_TIME,
    ENEMY_AGGRO_RADIUS,
    ENEMY_HIT_FLASH,
    ENEMY_MAX_HP,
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
    ORB_DAMAGE,
    ORB_SPEED,
    PARRY_STUN_TIME,
    SENTRY_BOLT_SPEED,
    SENTRY_FIRE_INTERVAL,
    SPITTER_FIRE_INTERVAL,
    TILE_SIZE,
)


def _tint_animations(
    animations: dict[str, dict[str, pygame.Surface]],
    tint: tuple[int, int, int],
) -> None:
    """Apply a subtle multiplicative color tint so archetypes read distinctly without new PNGs."""
    for dir_frames in animations.values():
        for pose, surf in dir_frames.items():
            tinted = surf.copy()
            tinted.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
            dir_frames[pose] = tinted


class BriarSpitter(Enemy):
    """Stationary turret enemy that fires slow orbs toward the player."""

    def __init__(self, x: int, y: int, hp: int = 2):
        super().__init__(x=x, y=y, hp=hp)
        self.speed = 0.0
        self.fallback_color = (148, 72, 112)
        self.fire_timer = SPITTER_FIRE_INTERVAL * 0.6
        self.windup_timer = 0.0
        _tint_animations(self.animations, (195, 130, 175))

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list[Projectile] | None = None,
    ) -> None:
        self._update_timers(dt)
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)

        to_player = pygame.Vector2(
            player_rect.centerx - self.rect.centerx,
            player_rect.centery - self.rect.centery,
        )
        dist = to_player.length()
        if dist > 0:
            self.facing = vector_to_facing(to_player, self.facing)

        if self.windup_timer > 0:
            self.windup_timer = max(0.0, self.windup_timer - dt)
            if self.windup_timer == 0 and projectiles is not None and dist > 0:
                projectiles.append(
                    Projectile(
                        center=self.rect.center,
                        direction=to_player,
                        speed=ORB_SPEED,
                        damage=ORB_DAMAGE,
                        color=(214, 92, 176),
                    )
                )
        elif 0 < dist <= ENEMY_AGGRO_RADIUS * 1.4:
            self.fire_timer -= dt
            if self.fire_timer <= 0:
                self.fire_timer = SPITTER_FIRE_INTERVAL
                self.windup_timer = 0.35

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        super().draw(surface, camera=camera)
        if self.windup_timer > 0:
            draw_rect = camera.apply_rect(self.rect) if camera else self.rect
            pygame.draw.circle(surface, (255, 170, 230), draw_rect.center, 10, width=2)


class BoarCharger(Enemy):
    """Charges in a straight line after telegraphing; briefly stunned on wall impact or parry."""

    def __init__(self, x: int, y: int, hp: int = ENEMY_MAX_HP + 1):
        super().__init__(x=x, y=y, hp=hp, contact_damage=1)
        self.fallback_color = (168, 92, 48)
        self.state = "idle"  # idle | telegraph | charge | stun
        self.state_timer = 0.0
        self.charge_dir = pygame.Vector2(0, 0)
        _tint_animations(self.animations, (235, 155, 110))

    def stun(self, duration: float = PARRY_STUN_TIME) -> None:
        self.state = "stun"
        self.state_timer = duration
        self.is_moving = False

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list[Projectile] | None = None,
    ) -> None:
        self._update_timers(dt)
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)

        to_player = pygame.Vector2(
            player_rect.centerx - self.rect.centerx,
            player_rect.centery - self.rect.centery,
        )
        dist = to_player.length()

        if self.state == "telegraph":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "charge"
                self.state_timer = 1.2
            return

        if self.state == "charge":
            self.state_timer -= dt
            prev_x, prev_y = self.rect.x, self.rect.y
            velocity = self.charge_dir * CHARGER_SPEED
            move_and_collide(self.rect, self.pos, velocity, dt, solid_rects)
            self.is_moving = True
            self._update_animation(dt)
            hit_wall = (self.rect.x == prev_x and abs(self.charge_dir.x) > 0.2) or (
                self.rect.y == prev_y and abs(self.charge_dir.y) > 0.2
            )
            if hit_wall or self.state_timer <= 0:
                self.stun(CHARGER_STUN_TIME)
            return

        if self.state == "stun":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "idle"
            return

        if 0 < dist <= ENEMY_AGGRO_RADIUS * 1.15:
            self.charge_dir = to_player.normalize()
            self.facing = vector_to_facing(self.charge_dir, self.facing)
            self.state = "telegraph"
            self.state_timer = CHARGER_TELEGRAPH_TIME
            self.is_moving = False
        else:
            super().update(dt, player_rect, solid_rects)

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        super().draw(surface, camera=camera)
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        if self.state == "telegraph":
            ring = pygame.Rect(
                draw_rect.centerx - TILE_SIZE // 2,
                draw_rect.centery - TILE_SIZE // 2,
                TILE_SIZE,
                TILE_SIZE,
            )
            pygame.draw.rect(surface, (255, 196, 68), ring, width=2, border_radius=6)
        elif self.state == "stun":
            pygame.draw.circle(surface, (245, 226, 130), (draw_rect.centerx, draw_rect.top - 4), 4)


class CrossbowSentry(Enemy):
    """World 2 ranged unit that fires crisp parryable bolts toward the player."""

    def __init__(self, x: int, y: int, hp: int = ENEMY_MAX_HP):
        super().__init__(x=x, y=y, hp=hp)
        self.speed = 0.0
        self.fallback_color = (90, 128, 168)
        self.fire_timer = SENTRY_FIRE_INTERVAL * 0.5
        self.windup_timer = 0.0
        _tint_animations(self.animations, (130, 175, 225))

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list[Projectile] | None = None,
    ) -> None:
        self._update_timers(dt)
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)

        to_player = pygame.Vector2(
            player_rect.centerx - self.rect.centerx,
            player_rect.centery - self.rect.centery,
        )
        dist = to_player.length()
        if dist > 0:
            self.facing = vector_to_facing(to_player, self.facing)

        if self.windup_timer > 0:
            self.windup_timer = max(0.0, self.windup_timer - dt)
            if self.windup_timer == 0 and projectiles is not None and dist > 0:
                projectiles.append(
                    Projectile(
                        center=self.rect.center,
                        direction=to_player,
                        speed=SENTRY_BOLT_SPEED,
                        damage=ORB_DAMAGE,
                        radius=6,
                        color=(255, 198, 72),
                    )
                )
        elif 0 < dist <= ENEMY_AGGRO_RADIUS * 1.6:
            self.fire_timer -= dt
            if self.fire_timer <= 0:
                self.fire_timer = SENTRY_FIRE_INTERVAL
                self.windup_timer = 0.3

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        super().draw(surface, camera=camera)
        if self.windup_timer > 0:
            draw_rect = camera.apply_rect(self.rect) if camera else self.rect
            pygame.draw.circle(surface, (255, 226, 130), draw_rect.center, 11, width=2)


class ShieldGuard(Enemy):
    """Armored melee guard that blocks frontal sword hits until staggered or hit by reflected bolts."""

    def __init__(self, x: int, y: int, hp: int = ENEMY_MAX_HP + 1):
        super().__init__(x=x, y=y, hp=hp, contact_damage=1)
        self.speed = 92
        self.fallback_color = (120, 128, 140)
        self.stun_timer = 0.0
        self.block_flash_timer = 0.0
        _tint_animations(self.animations, (150, 165, 185))

    def stun(self, duration: float = PARRY_STUN_TIME) -> None:
        self.stun_timer = duration
        self.is_moving = False

    def take_damage(
        self,
        amount: int,
        knockback_dir: pygame.Vector2,
        solid_rects: list[pygame.Rect],
        knockback_px: float = 0.0,
        invuln_time: float = 0.0,
        hit_flash_time: float = ENEMY_HIT_FLASH,
        bypass_shield: bool = False,
    ) -> bool:
        if not bypass_shield and self.stun_timer <= 0 and knockback_dir.length_squared() > 0:
            forward = DIRECTION_VECTORS[self.facing]
            incoming = knockback_dir.normalize()
            # Frontal hit opposes the guard's facing vector
            if forward.dot(incoming) <= -0.35:
                self.block_flash_timer = 0.16
                return False
        return super().take_damage(
            amount=amount,
            knockback_dir=knockback_dir,
            solid_rects=solid_rects,
            knockback_px=knockback_px,
            invuln_time=invuln_time,
            hit_flash_time=hit_flash_time,
        )

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list[Projectile] | None = None,
    ) -> None:
        if self.block_flash_timer > 0:
            self.block_flash_timer = max(0.0, self.block_flash_timer - dt)
        if self.stun_timer > 0:
            self._update_timers(dt)
            if self.attack_cooldown_timer > 0:
                self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)
            self.stun_timer = max(0.0, self.stun_timer - dt)
            self.is_moving = False
            return
        super().update(dt, player_rect, solid_rects, projectiles)

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        super().draw(surface, camera=camera)
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        if self.stun_timer > 0:
            pygame.draw.circle(surface, (245, 226, 130), (draw_rect.centerx, draw_rect.top - 4), 4)
            return

        # Draw a crisp directional shield plate on the guard's front edge
        forward = DIRECTION_VECTORS[self.facing]
        color = (225, 245, 255) if self.block_flash_timer > 0 else (168, 184, 206)
        if forward.x != 0:
            shield = pygame.Rect(0, 0, 6, 26)
            shield.center = (
                round(draw_rect.centerx + forward.x * (draw_rect.width // 2 + 2)),
                draw_rect.centery,
            )
        else:
            shield = pygame.Rect(0, 0, 26, 6)
            shield.center = (
                draw_rect.centerx,
                round(draw_rect.centery + forward.y * (draw_rect.height // 2 + 2)),
            )
        pygame.draw.rect(surface, color, shield, border_radius=2)
        pygame.draw.rect(surface, (42, 48, 58), shield, width=1, border_radius=2)


class EmberBolt:
    """Parryable bolt fired in a fan by ForgeWarden."""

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
        self.owner = "enemy"
        self.from_player = False
        self.alive = True
        self.rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        self.age = 0.0

    @property
    def is_alive(self) -> bool:
        return self.alive

    def reflect(self, new_dir: pygame.Vector2 | None = None) -> None:
        speed = max(self.velocity.length(), FORGE_WARDEN_BOLT_SPEED) * 1.25
        if new_dir is not None and new_dir.length_squared() > 0:
            self.velocity = new_dir.normalize() * speed
        else:
            self.velocity = -self.velocity * 1.25
        self.owner = "player"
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
    """Fast Ashen Forge skirmisher that hops/dashes in short bursts."""

    def __init__(self, x: int, y: int, hp: int = CINDER_IMP_HP):
        super().__init__(x=x, y=y, hp=hp)
        self.state = "idle"
        self.state_timer = 0.0
        self.dash_cooldown = 0.45
        self.dash_dir = pygame.Vector2(0, 1)
        self.hop_phase = 0.0
        self.fallback_color = (214, 72, 38)
        _tint_animations(self.animations, (255, 118, 68))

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
        self._update_timers(dt)
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)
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
            if dist > 0:
                self.dash_dir = to_player.normalize()
            if self.state_timer <= 0:
                self.state = "dash"
                self.state_timer = CINDER_IMP_DASH_TIME
            return
        if self.state == "dash":
            self.state_timer -= dt
            move_and_collide(
                self.rect,
                self.pos,
                self.dash_dir * CINDER_IMP_DASH_SPEED,
                dt,
                solid_rects,
            )
            if self.state_timer <= 0:
                self.state = "idle"
                self.dash_cooldown = CINDER_IMP_DASH_COOLDOWN
            return

        if dist <= CINDER_IMP_AGGRO_RANGE and dist > 0:
            direction = to_player / dist
            if self.dash_cooldown <= 0 and dist <= 145.0:
                self.dash_dir = direction
                self.state = "telegraph"
                self.state_timer = CINDER_IMP_TELEGRAPH_TIME
                return
            move_and_collide(
                self.rect,
                self.pos,
                direction * CINDER_IMP_SPEED,
                dt,
                solid_rects,
            )
            self.is_moving = True
        else:
            self.is_moving = False

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if not self.is_alive:
            return
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        hop_y = -abs(int(math.sin(self.hop_phase) * 3)) if self.is_moving else 0
        cx, cy = draw_rect.centerx, draw_rect.centery + hop_y
        pygame.draw.ellipse(
            surface,
            (28, 18, 18),
            pygame.Rect(draw_rect.centerx - 9, draw_rect.bottom - 5, 18, 6),
        )
        if self.state == "telegraph":
            pygame.draw.circle(surface, FORGE_EMBER_COLOR, (cx, cy), 14, width=2)
        body_color = (255, 224, 128) if self.state == "stunned" else (214, 72, 38)
        trim_color = (255, 178, 72) if self.state != "stunned" else (120, 88, 60)
        pygame.draw.rect(surface, body_color, (cx - 8, cy - 8, 16, 16), border_radius=4)
        pygame.draw.rect(surface, trim_color, (cx - 8, cy - 8, 16, 16), width=2, border_radius=4)
        pygame.draw.polygon(surface, (62, 32, 30), [(cx - 7, cy - 7), (cx - 10, cy - 13), (cx - 3, cy - 9)])
        pygame.draw.polygon(surface, (62, 32, 30), [(cx + 7, cy - 7), (cx + 10, cy - 13), (cx + 3, cy - 9)])
        eye_color = (255, 248, 200) if self.state != "stunned" else (90, 54, 44)
        pygame.draw.rect(surface, eye_color, (cx - 5, cy - 3, 3, 3))
        pygame.draw.rect(surface, eye_color, (cx + 2, cy - 3, 3, 3))


class ForgeWarden(Enemy):
    """World 3 boss: armored fire knight alternating slam-dashes and ember-bolt fans."""

    is_boss = True

    def __init__(self, x: int, y: int, hp: int = FORGE_WARDEN_HP):
        super().__init__(x=x, y=y, hp=hp)
        self.rect.width = 36
        self.rect.height = 38
        self.rect.topleft = (x + 6, y + 5)
        self.pos = pygame.Vector2(self.rect.topleft)
        self.state = "chase"
        self.state_timer = 0.0
        self.attack_cooldown = 0.85
        self.next_pattern = "dash"
        self.dash_dir = pygame.Vector2(0, 1)
        self.pending_bolts: list[EmberBolt] = []
        self.pulse = 0.0
        self.fallback_color = (78, 56, 58)
        _tint_animations(self.animations, (186, 84, 62))

    def stun(self, duration: float = 0.0) -> None:
        super().stun(duration)
        self.state = "stunned"
        self.state_timer = max(self.state_timer, duration * 0.75)
        self.attack_cooldown = max(self.attack_cooldown, duration + 0.45)

    def _spawn_ember_fan(self, target: pygame.Vector2) -> None:
        base_angle = math.atan2(target.y, target.x) if target.length_squared() > 0 else math.pi / 2
        spread_rad = math.radians(FORGE_WARDEN_BOLT_SPREAD_DEG)
        start = base_angle - spread_rad / 2.0
        step = spread_rad / max(1, FORGE_WARDEN_BOLT_COUNT - 1)
        for i in range(FORGE_WARDEN_BOLT_COUNT):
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
        self._update_timers(dt)
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)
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
            move_and_collide(
                self.rect,
                self.pos,
                self.dash_dir * FORGE_WARDEN_DASH_SPEED,
                dt,
                solid_rects,
            )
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
                    projectiles.extend(self.pending_bolts)
                self.pending_bolts.clear()
                self.state = "chase"
                self.attack_cooldown = FORGE_WARDEN_ATTACK_COOLDOWN
                self.next_pattern = "dash"
            return

        if dist > 0:
            move_and_collide(
                self.rect,
                self.pos,
                (to_player / dist) * FORGE_WARDEN_SPEED,
                dt,
                solid_rects,
            )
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
        pygame.draw.ellipse(surface, (24, 14, 14), pygame.Rect(cx - 18, draw_rect.bottom - 7, 36, 10))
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
        pygame.draw.rect(surface, armor, (cx - 16, cy - 12, 32, 28), border_radius=5)
        pygame.draw.rect(surface, plate, (cx - 18, cy - 10, 8, 14), border_radius=3)
        pygame.draw.rect(surface, plate, (cx + 10, cy - 10, 8, 14), border_radius=3)
        pygame.draw.rect(surface, (112, 78, 72), (cx - 11, cy - 22, 22, 14), border_radius=4)
        pygame.draw.rect(surface, visor, (cx - 7, cy - 16, 14, 4))
        pygame.draw.polygon(surface, FORGE_ACCENT_COLOR, [(cx - 5, cy - 22), (cx, cy - 30), (cx + 5, cy - 22)])
        bar_w = 40
        bx = cx - bar_w // 2
        by = cy - 37
        ratio = max(0.0, min(1.0, self.hp / max(1, self.max_hp)))
        pygame.draw.rect(surface, (28, 18, 18), (bx - 1, by - 1, 42, 7))
        pygame.draw.rect(surface, FORGE_ACCENT_COLOR, (bx, by, round(bar_w * ratio), 5))
