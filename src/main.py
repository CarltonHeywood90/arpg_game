import sys
import pygame
from arena import Arena
from enemy import Enemy
from physics import DIRECTION_VECTORS
from player import Player
from settings import (
    COLOR_BG,
    ENEMY_INVULN_TIME,
    ENEMY_KNOCKBACK,
    FPS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHOW_DEBUG_HITBOXES,
    TILE_SIZE,
)


def spawn_enemies() -> list[Enemy]:
    return [
        Enemy(TILE_SIZE * 2, TILE_SIZE * 2),
        Enemy(TILE_SIZE * 13, TILE_SIZE * 9),
    ]


def draw_hp_bar(
    surface: pygame.Surface,
    x: int,
    y: int,
    hp: int,
    max_hp: int,
) -> None:
    """Draw a compact segmented pixel-style HP bar."""
    seg_w, seg_h, gap = 16, 12, 3
    for i in range(max_hp):
        seg_rect = pygame.Rect(x + i * (seg_w + gap), y, seg_w, seg_h)
        fill_color = (205, 58, 52) if i < hp else (58, 42, 38)
        pygame.draw.rect(surface, fill_color, seg_rect, border_radius=2)
        pygame.draw.rect(surface, (235, 224, 198), seg_rect, width=1, border_radius=2)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Training Arena - Sword Thrust Combat")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)
    banner_font = pygame.font.SysFont(None, 36)

    arena = Arena()
    player = Player(*arena.player_spawn)
    enemies = spawn_enemies()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE and player.is_alive:
                    print(
                        f"[INPUT] SPACE pressed | facing={player.facing} | "
                        f"thrust_timer={player.thrust_timer:.2f} | cd={player.cooldown_timer:.2f}"
                    )
                    player.start_thrust()
                elif event.key == pygame.K_r:
                    player = Player(*arena.player_spawn)
                    enemies = spawn_enemies()

        player.update(dt, arena.solid_rects)
        for enemy in enemies:
            enemy.update(dt, player.rect, arena.solid_rects)

        sword_hitbox = player.get_sword_hitbox()
        knockback_dir = DIRECTION_VECTORS[player.facing]

        if sword_hitbox is not None:
            for enemy in enemies:
                collided = sword_hitbox.colliderect(enemy.rect)
                if collided and id(enemy) not in player.hit_targets:
                    hit = enemy.take_damage(
                        amount=1,
                        knockback_dir=knockback_dir,
                        solid_rects=arena.solid_rects,
                        knockback_px=ENEMY_KNOCKBACK,
                        invuln_time=ENEMY_INVULN_TIME,
                    )
                    if hit:
                        player.hit_targets.add(id(enemy))
                        print(f"[HIT] Enemy {id(enemy)} hit! HP left: {enemy.hp}")

        # Remove defeated enemies
        enemies = [enemy for enemy in enemies if enemy.is_alive]

        # Enemy contact attacks against player
        if player.is_alive:
            for enemy in enemies:
                if enemy.try_contact_attack(player, arena.solid_rects):
                    print(f"[PLAYER HIT] HP left: {player.hp}/{player.max_hp}")

        screen.fill(COLOR_BG)
        arena.draw(screen)

        for enemy in enemies:
            enemy.draw(screen)
        player.draw(screen)

        if SHOW_DEBUG_HITBOXES and sword_hitbox is not None:
            pygame.draw.rect(screen, (255, 220, 60), sword_hitbox, width=2)

        # HUD
        draw_hp_bar(screen, 12, 12, player.hp, player.max_hp)
        hud_text = font.render(
            f"SPACE: Thrust   R: Restart   Enemies Left: {len(enemies)}",
            True,
            (245, 238, 220),
        )
        screen.blit(hud_text, (12 + player.max_hp * 19 + 10, 10))

        if not player.is_alive:
            overlay = pygame.Surface((SCREEN_WIDTH, 64), pygame.SRCALPHA)
            overlay.fill((20, 16, 14, 200))
            screen.blit(overlay, (0, SCREEN_HEIGHT // 2 - 32))
            defeated_text = banner_font.render(
                "Defeated! Press R to restart",
                True,
                (245, 220, 200),
            )
            text_rect = defeated_text.get_rect(
                center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            )
            screen.blit(defeated_text, text_rect)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
