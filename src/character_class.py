from pathlib import Path
import random
import pygame
from settings import (
    TILE_SIZE,
    PLAYER_SPEED,
    ENEMY_SPEED,
    ENEMY_AGGRO_RADIUS,
    COLOR_PLAYER,
    COLOR_ENEMY,
    SWORD_ACTIVE_TIME,
    SWORD_COOLDOWN,
    SWORD_REACH,
    SWORD_THICKNESS,
)

DIRECTIONS = ("front", "back", "left", "right")
WALK_SEQUENCE = ("step1", "idle", "step2", "step3")
ANIMATION_INTERVAL = 0.14
THRUST_SEQUENCE = ("thrust1", "thrust2", "thrust3")


class Character:
    """Shared base for entities with 4-way walk animation and stockade collision."""

    def __init__(
        self,
        x: int,
        y: int,
        speed: float,
        sprite_dir: str,
        fallback_color: tuple[int, int, int],
        outline_color: tuple[int, int, int],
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

        self.facing = "front"
        self.is_moving = False
        self.anim_timer = 0.0
        self.anim_index = 0

        self.animations = self._load_animations(sprite_dir)

    def _load_animations(
            self, sprite_dir: str
        ) -> dict[str, dict[str, pygame.Surface]]:
            base = Path(sprite_dir)
            frames: dict[str, dict[str, pygame.Surface]] = {d: {} for d in DIRECTIONS}
            all_poses = ("idle", "step1", "step2", "step3", *THRUST_SEQUENCE)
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
                print(f"[ASSET WARNING] Missing {len(missing)} sprite(s) in {base}: {missing[:4]}...")
            else:
                print(f"[ASSET OK] Loaded all {len(DIRECTIONS) * len(all_poses)} sprites from {base}")
            return frames

    def _update_facing(self, direction: pygame.Vector2) -> None:
        if abs(direction.x) >= abs(direction.y):
            if direction.x < 0:
                self.facing = "left"
            elif direction.x > 0:
                self.facing = "right"
        else:
            if direction.y < 0:
                self.facing = "back"
            elif direction.y > 0:
                self.facing = "front"

    def _move_and_collide(
        self, direction: pygame.Vector2, dt: float, solid_rects: list[pygame.Rect]
    ) -> None:
        self.is_moving = direction.length_squared() > 0
        move_vec = pygame.Vector2(0, 0)

        if self.is_moving:
            self._update_facing(direction)
            move_vec = direction.normalize()

        self.pos.x += move_vec.x * self.speed * dt
        self.rect.x = round(self.pos.x)
        for wall in solid_rects:
            if self.rect.colliderect(wall):
                if move_vec.x > 0:
                    self.rect.right = wall.left
                elif move_vec.x < 0:
                    self.rect.left = wall.right
                self.pos.x = self.rect.x

        self.pos.y += move_vec.y * self.speed * dt
        self.rect.y = round(self.pos.y)
        for wall in solid_rects:
            if self.rect.colliderect(wall):
                if move_vec.y > 0:
                    self.rect.bottom = wall.top
                elif move_vec.y < 0:
                    self.rect.top = wall.bottom
                self.pos.y = self.rect.y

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

    def draw(self, surface: pygame.Surface) -> None:
        sprite = self._get_current_sprite()
        if sprite:
            draw_x = self.rect.centerx - TILE_SIZE // 2
            draw_y = self.rect.centery - TILE_SIZE // 2
            surface.blit(sprite, (draw_x, draw_y))
        else:
            pygame.draw.rect(surface, self.fallback_color, self.rect, border_radius=6)
            pygame.draw.rect(
                surface, self.outline_color, self.rect, width=2, border_radius=6
            )


class Player(Character):
    def __init__(self, x: int, y: int):
        super().__init__(
            x=x,
            y=y,
            speed=PLAYER_SPEED,
            sprite_dir="assets/sprites/player",
            fallback_color=COLOR_PLAYER,
            outline_color=(25, 60, 35),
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
        if self.thrust_timer > 0:
            self.thrust_timer = max(0.0, self.thrust_timer - dt)
        if self.cooldown_timer > 0:
            self.cooldown_timer = max(0.0, self.cooldown_timer - dt)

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

        self._move_and_collide(direction, dt, solid_rects)
        self._update_animation(dt)

    # In src/character_class.py inside Player.start_thrust():
    def start_thrust(self) -> None:
        if self.thrust_timer <= 0 and self.cooldown_timer <= 0:
            self.thrust_timer = SWORD_ACTIVE_TIME
            self.cooldown_timer = SWORD_COOLDOWN
            self.hit_targets.clear()
            self.is_moving = False
            print(f"[THRUST START] facing={self.facing}, active={self.thrust_timer:.2f}s, cd={self.cooldown_timer:.2f}s")
        else:
            print(f"[THRUST BLOCKED] thrust_timer={self.thrust_timer:.2f}, cooldown_timer={self.cooldown_timer:.2f}")

    def get_sword_hitbox(self) -> pygame.Rect | None:
        if self.thrust_timer <= 0 or SWORD_ACTIVE_TIME <= 0:
            return None
        progress = 1.0 - (self.thrust_timer / SWORD_ACTIVE_TIME)
        if not (0.25 <= progress <= 0.78):
            return None

        if self.facing == "right":
            return pygame.Rect(
                self.rect.right,
                self.rect.centery - SWORD_THICKNESS // 2,
                SWORD_REACH,
                SWORD_THICKNESS,
            )
        if self.facing == "left":
            return pygame.Rect(
                self.rect.left - SWORD_REACH,
                self.rect.centery - SWORD_THICKNESS // 2,
                SWORD_REACH,
                SWORD_THICKNESS,
            )
        if self.facing == "front":
            return pygame.Rect(
                self.rect.centerx - SWORD_THICKNESS // 2,
                self.rect.bottom,
                SWORD_THICKNESS,
                SWORD_REACH,
            )
        return pygame.Rect(
            self.rect.centerx - SWORD_THICKNESS // 2,
            self.rect.top - SWORD_REACH,
            SWORD_THICKNESS,
            SWORD_REACH,
        )


class Enemy(Character):
    def __init__(self, x: int, y: int, hp: int = 3):
        super().__init__(
            x=x,
            y=y,
            speed=ENEMY_SPEED,
            sprite_dir="assets/sprites/enemy",
            fallback_color=COLOR_ENEMY,
            outline_color=(52, 74, 24),
        )
        self.hp = hp
        self.wander_timer = 0.0
        self.wander_dir = pygame.Vector2(0, 0)
        self.hit_flash_timer = 0.0

    def _pick_wander_direction(self) -> pygame.Vector2:
        choices = [
            pygame.Vector2(0, 0),
            pygame.Vector2(1, 0),
            pygame.Vector2(-1, 0),
            pygame.Vector2(0, 1),
            pygame.Vector2(0, -1),
        ]
        return random.choice(choices)

    def take_damage(
        self,
        amount: int,
        knockback_dir: pygame.Vector2,
        solid_rects: list[pygame.Rect],
        knockback_px: float = 18.0,
    ) -> None:
        self.hp -= amount
        self.hit_flash_timer = 0.12
        if knockback_dir.length_squared() > 0:
            push = knockback_dir.normalize() * knockback_px
            self._move_and_collide(push, 1.0, solid_rects)

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect,
        solid_rects: list[pygame.Rect],
    ) -> None:
        if self.hit_flash_timer > 0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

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

        self._move_and_collide(direction, dt, solid_rects)
        self._update_animation(dt)

    def draw(self, surface: pygame.Surface) -> None:
        super().draw(surface)
        if self.hit_flash_timer > 0:
            flash_rect = pygame.Rect(
                self.rect.centerx - TILE_SIZE // 2,
                self.rect.centery - TILE_SIZE // 2,
                TILE_SIZE,
                TILE_SIZE,
            )
            pygame.draw.rect(surface, (255, 235, 200), flash_rect, width=2, border_radius=4)