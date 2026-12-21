import pygame
from enemy import Enemy
from physics import move_and_collide, vector_to_facing
from projectiles import Projectile
from settings import (
    CHARGER_SPEED,
    CHARGER_STUN_TIME,
    CHARGER_TELEGRAPH_TIME,
    ENEMY_AGGRO_RADIUS,
    ENEMY_MAX_HP,
    ORB_DAMAGE,
    ORB_SPEED,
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
    """Charges in a straight line after telegraphing; briefly stunned on wall impact."""

    def __init__(self, x: int, y: int, hp: int = ENEMY_MAX_HP + 1):
        super().__init__(x=x, y=y, hp=hp, contact_damage=1)
        self.fallback_color = (168, 92, 48)
        self.state = "idle"  # idle | telegraph | charge | stun
        self.state_timer = 0.0
        self.charge_dir = pygame.Vector2(0, 0)
        _tint_animations(self.animations, (235, 155, 110))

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
                self.state = "stun"
                self.state_timer = CHARGER_STUN_TIME
                self.is_moving = False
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
