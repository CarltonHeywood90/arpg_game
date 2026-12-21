from pathlib import Path
import pygame
from physics import DIRECTIONS, move_and_collide, vector_to_facing
from settings import ENEMY_HIT_FLASH, TILE_SIZE

WALK_SEQUENCE = ("step1", "idle", "step2", "step3")
BASE_POSES = ("idle", "step1", "step2", "step3")
ANIMATION_INTERVAL = 0.14


class Character:
    """Shared base for entities with 4-way walk animation, HP, and stockade collision."""

    def __init__(
        self,
        x: int,
        y: int,
        speed: float,
        sprite_dir: str | Path,
        fallback_color: tuple[int, int, int],
        outline_color: tuple[int, int, int],
        max_hp: int = 1,
        extra_poses: tuple[str, ...] = (),
    ):
        margin = 8
        self.rect = pygame.Rect(
            x + margin // 2,
            y + margin // 2,
            TILE_SIZE - margin,
            TILE_SIZE - margin,
        )
        self.pos = pygame.Vector2(self.rect.topleft)
        self.speed = speed
        self.fallback_color = fallback_color
        self.outline_color = outline_color

        self.max_hp = max_hp
        self.hp = max_hp
        self.invuln_timer = 0.0
        self.hit_flash_timer = 0.0

        self.facing = "front"
        self.is_moving = False
        self.anim_timer = 0.0
        self.anim_index = 0

        self.animations = self._load_animations(sprite_dir, extra_poses)

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def _update_timers(self, dt: float) -> None:
        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.hit_flash_timer > 0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

    def set_position(self, x: int, y: int) -> None:
        """Move entity directly to a tile/pixel spawn while preserving collider margin."""
        margin = 8
        self.rect.topleft = (x + margin // 2, y + margin // 2)
        self.pos.update(self.rect.topleft)

    def take_damage(
        self,
        amount: int,
        knockback_dir: pygame.Vector2,
        solid_rects: list[pygame.Rect],
        knockback_px: float = 0.0,
        invuln_time: float = 0.0,
        hit_flash_time: float = ENEMY_HIT_FLASH,
    ) -> bool:
        """Apply damage, invulnerability, hit flash, and knockback. Returns True if hit landed."""
        if self.invuln_timer > 0 or not self.is_alive:
            return False

        self.hp = max(0, self.hp - amount)
        self.invuln_timer = invuln_time
        self.hit_flash_timer = hit_flash_time

        if knockback_dir.length_squared() > 0 and knockback_px > 0:
            push = knockback_dir.normalize() * knockback_px
            move_and_collide(self.rect, self.pos, push, 1.0, solid_rects)

        return True

    def _load_animations(
        self,
        sprite_dir: str | Path,
        extra_poses: tuple[str, ...] = (),
    ) -> dict[str, dict[str, pygame.Surface]]:
        base = Path(sprite_dir)
        frames: dict[str, dict[str, pygame.Surface]] = {d: {} for d in DIRECTIONS}
        all_poses = (*BASE_POSES, *extra_poses)
        missing: list[str] = []

        for direction in DIRECTIONS:
            for pose in all_poses:
                file_path = base / f"{direction}_{pose}.png"
                if file_path.exists():
                    img = pygame.image.load(file_path).convert_alpha()
                    frames[direction][pose] = pygame.transform.scale(
                        img, (TILE_SIZE, TILE_SIZE)
                    )
                else:
                    missing.append(str(file_path))

        if missing:
            print(
                f"[ASSET WARNING] Missing {len(missing)} sprite(s) in {base}: "
                f"{missing[:4]}..."
            )
        else:
            print(
                f"[ASSET OK] Loaded all {len(DIRECTIONS) * len(all_poses)} sprites "
                f"from {base}"
            )
        return frames

    def _move_with_facing(
        self,
        direction: pygame.Vector2,
        dt: float,
        solid_rects: list[pygame.Rect],
    ) -> None:
        self.is_moving = direction.length_squared() > 0
        velocity = pygame.Vector2(0, 0)

        if self.is_moving:
            self.facing = vector_to_facing(direction, self.facing)
            velocity = direction.normalize() * self.speed

        move_and_collide(self.rect, self.pos, velocity, dt, solid_rects)

    def _update_animation(self, dt: float) -> None:
        if not self.is_moving:
            self.anim_timer = 0.0
            self.anim_index = 0
            return

        self.anim_timer += dt
        if self.anim_timer >= ANIMATION_INTERVAL:
            self.anim_timer -= ANIMATION_INTERVAL
            self.anim_index = (self.anim_index + 1) % len(WALK_SEQUENCE)

    def _get_current_sprite(self) -> pygame.Surface | None:
        dir_frames = self.animations.get(self.facing, {})
        if not dir_frames:
            return None

        if not self.is_moving:
            return dir_frames.get("idle")

        desired_pose = WALK_SEQUENCE[self.anim_index]
        return dir_frames.get(desired_pose) or dir_frames.get("idle")

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        draw_rect = camera.apply_rect(self.rect) if camera else self.rect
        sprite = self._get_current_sprite()
        if sprite:
            draw_x = draw_rect.centerx - TILE_SIZE // 2
            draw_y = draw_rect.centery - TILE_SIZE // 2
            surface.blit(sprite, (draw_x, draw_y))
        else:
            pygame.draw.rect(surface, self.fallback_color, draw_rect, border_radius=6)
            pygame.draw.rect(
                surface, self.outline_color, draw_rect, width=2, border_radius=6
            )
