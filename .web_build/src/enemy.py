import random
import pygame
from entity import Character
from settings import (
    COLOR_ENEMY,
    ENEMY_AGGRO_RADIUS,
    ENEMY_ATTACK_COOLDOWN,
    ENEMY_CONTACT_DAMAGE,
    ENEMY_MAX_HP,
    ENEMY_SPEED,
    PLAYER_INVULN_TIME,
    PLAYER_KNOCKBACK,
    SHOW_DEBUG_HITBOXES,
    SPRITES_DIR,
    TILE_SIZE,
)


class Enemy(Character):
    def __init__(
        self,
        x: int,
        y: int,
        hp: int = ENEMY_MAX_HP,
        contact_damage: int = ENEMY_CONTACT_DAMAGE,
        attack_cooldown: float = ENEMY_ATTACK_COOLDOWN,
    ):
        super().__init__(
            x=x,
            y=y,
            speed=ENEMY_SPEED,
            sprite_dir=SPRITES_DIR / "enemy",
            fallback_color=COLOR_ENEMY,
            outline_color=(52, 74, 24),
            max_hp=hp,
        )
        self.contact_damage = contact_damage
        self.attack_cooldown = attack_cooldown
        self.attack_cooldown_timer = 0.0
        self.wander_timer = 0.0
        self.wander_dir = pygame.Vector2(0, 0)

    def _pick_wander_direction(self) -> pygame.Vector2:
        choices = [
            pygame.Vector2(0, 0),
            pygame.Vector2(1, 0),
            pygame.Vector2(-1, 0),
            pygame.Vector2(0, 1),
            pygame.Vector2(0, -1),
        ]
        return random.choice(choices)

    def can_attack(self) -> bool:
        return self.is_alive and self.attack_cooldown_timer <= 0

    def try_contact_attack(
        self,
        player: Character,
        solid_rects: list[pygame.Rect],
    ) -> bool:
        """Deal contact damage with knockback if overlapping player and off cooldown."""
        if not self.can_attack() or not self.rect.colliderect(player.rect):
            return False

        knockback_dir = pygame.Vector2(
            player.rect.centerx - self.rect.centerx,
            player.rect.centery - self.rect.centery,
        )
        if knockback_dir.length_squared() == 0:
            knockback_dir = pygame.Vector2(1, 0)

        landed = player.take_damage(
            amount=self.contact_damage,
            knockback_dir=knockback_dir,
            solid_rects=solid_rects,
            knockback_px=PLAYER_KNOCKBACK,
            invuln_time=PLAYER_INVULN_TIME,
        )
        if landed:
            self.attack_cooldown_timer = self.attack_cooldown
        return landed

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
        projectiles: list | None = None,
    ) -> None:
        self._update_timers(dt)
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer = max(0.0, self.attack_cooldown_timer - dt)

        to_player = pygame.Vector2(
            player_rect.centerx - self.rect.centerx,
            player_rect.centery - self.rect.centery,
        )
        dist = to_player.length()

        if 0 < dist <= ENEMY_AGGRO_RADIUS:
            direction = to_player
        else:
            self.wander_timer -= dt
            if self.wander_timer <= 0:
                self.wander_timer = random.uniform(0.6, 1.6)
                self.wander_dir = self._pick_wander_direction()
            direction = self.wander_dir

        self._move_with_facing(direction, dt, solid_rects)
        self._update_animation(dt)

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        super().draw(surface, camera=camera)
        if SHOW_DEBUG_HITBOXES and self.hit_flash_timer > 0:
            draw_rect = camera.apply_rect(self.rect) if camera else self.rect
            flash_rect = pygame.Rect(
                draw_rect.centerx - TILE_SIZE // 2,
                draw_rect.centery - TILE_SIZE // 2,
                TILE_SIZE,
                TILE_SIZE,
            )
            pygame.draw.rect(
                surface, (255, 235, 200), flash_rect, width=2, border_radius=4
            )
            
    def stun(self, duration: float = 0.0) -> None:
        """Optional hook for enemies that can be staggered by a parry."""
        self.attack_cooldown_timer = max(self.attack_cooldown_timer, duration)
        self.is_moving = False
