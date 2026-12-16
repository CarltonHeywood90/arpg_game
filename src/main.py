import sys
import pygame
from settings import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    TILE_SIZE,
    FPS,
    COLOR_BG,
)
from arena import Arena
from character_class import Player, Enemy


def spawn_enemies() -> list[Enemy]:
    return [
        Enemy(TILE_SIZE * 2, TILE_SIZE * 2),
        Enemy(TILE_SIZE * 13, TILE_SIZE * 9),
    ]


def get_knockback_vector(facing: str) -> pygame.Vector2:
    vectors = {
        "right": pygame.Vector2(1, 0),
        "left": pygame.Vector2(-1, 0),
        "front": pygame.Vector2(0, 1),
        "back": pygame.Vector2(0, -1),
    }
    return vectors.get(facing, pygame.Vector2(0, 0))


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Training Arena - Sword Thrust Combat")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)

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
                elif event.key == pygame.K_SPACE:
                    print(
                        f"[INPUT] SPACE pressed | facing={player.facing} | "
                        f"thrust_timer={player.thrust_timer:.2f} | cd={player.cooldown_timer:.2f}"
                    )
                    player.start_thrust()
                elif event.key == pygame.K_r:
                    enemies = spawn_enemies()

        player.update(dt, arena.solid_rects)
        for enemy in enemies:
            enemy.update(dt, player.rect, arena.solid_rects)

        sword_hitbox = player.get_sword_hitbox()
        knockback_dir = get_knockback_vector(player.facing)

        if sword_hitbox is not None:
            for enemy in enemies:
                collided = sword_hitbox.colliderect(enemy.rect)
                if collided and id(enemy) not in player.hit_targets:
                    player.hit_targets.add(id(enemy))
                    enemy.take_damage(1, knockback_dir, arena.solid_rects)
                    print(f"[HIT] Enemy {id(enemy)} hit! HP left: {enemy.hp}")

        # Remove defeated enemies
        enemies = [enemy for enemy in enemies if enemy.hp > 0]

        screen.fill(COLOR_BG)
        arena.draw(screen)

        for enemy in enemies:
            enemy.draw(screen)
        player.draw(screen)

        # Optional debug view of the active sword hitbox so you can tune reach
        if sword_hitbox is not None:
            pygame.draw.rect(screen, (255, 220, 60), sword_hitbox, width=2)

        hud_text = font.render(
            f"SPACE: Thrust   R: Respawn Goblins   Enemies Left: {len(enemies)}",
            True,
            (245, 238, 220),
        )
        screen.blit(hud_text, (12, 10))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()