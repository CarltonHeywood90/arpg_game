import random
import sys
import pygame
from camera import Camera
from physics import DIRECTION_VECTORS
from pickup import HealthPickup
from player import Player
from projectiles import Projectile
from settings import (
    COLOR_BG,
    ENEMY_INVULN_TIME,
    ENEMY_KNOCKBACK,
    FPS,
    HEALTH_DROP_CHANCE,
    PLAYER_INVULN_TIME,
    PLAYER_KNOCKBACK,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHOW_DEBUG_HITBOXES,
    SPIKE_DAMAGE,
    START_ROOM,
)
from world import World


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
    pygame.display.set_caption("Training Arena - Ironwood Vertical Slice")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)
    banner_font = pygame.font.SysFont(None, 32)

    world = World()
    camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
    arena, enemies, _ = world.load_room(START_ROOM)
    player = Player(*arena.player_spawn)
    pickups: list[HealthPickup] = []
    projectiles: list[Projectile] = []
    toast_text = ""
    toast_timer = 0.0
    camera.snap_to(player.rect, arena.width, arena.height)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        if toast_timer > 0:
            toast_timer = max(0.0, toast_timer - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE and player.is_alive:
                    player.start_thrust()
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT) and player.is_alive:
                    player.start_dash()
                elif event.key == pygame.K_r:
                    world.reset()
                    arena, enemies, _ = world.load_room(START_ROOM)
                    player = Player(*arena.player_spawn)
                    pickups.clear()
                    projectiles.clear()
                    toast_timer = 0.0
                    camera.snap_to(player.rect, arena.width, arena.height)

        world.update(dt)
        player.update(dt, arena.solid_rects)

        # Doorway transition between rooms
        if player.is_alive:
            transition = world.check_door_transition(arena, player.rect)
            if transition is not None:
                target_room, target_spawn = transition
                arena, enemies, _ = world.load_room(target_room)
                player.set_position(*target_spawn)
                player.hit_targets.clear()
                pickups.clear()
                projectiles.clear()
                camera.snap_to(player.rect, arena.width, arena.height)
                print(f"[ROOM] Entered {arena.name} ({target_room})")

        # Relic pickup (Windstep Boots)
        if player.is_alive and arena.relic is not None:
            if player.rect.colliderect(arena.relic["rect"]):
                relic_id = arena.relic["id"]
                relic_name = arena.relic["name"]
                world.flags.add(relic_id)
                if relic_id == "boots":
                    player.has_dash = True
                arena.relic = None
                toast_text = f"Earned {relic_name}! Press SHIFT to dash"
                toast_timer = 3.5
                print(f"[RELIC] Obtained {relic_name} ({relic_id})")

        # Pause enemy AI while player is defeated so they hold still behind the banner
        if player.is_alive:
            for enemy in enemies:
                try:
                    enemy.update(dt, player.rect, arena.solid_rects, projectiles)
                except TypeError:
                    enemy.update(dt, player.rect, arena.solid_rects)

        # Sword hits
        sword_hitbox = player.get_sword_hitbox()
        knockback_dir = DIRECTION_VECTORS[player.facing]
        if sword_hitbox is not None:
            for enemy in enemies:
                if sword_hitbox.colliderect(enemy.rect) and id(enemy) not in player.hit_targets:
                    hit = enemy.take_damage(
                        amount=1,
                        knockback_dir=knockback_dir,
                        solid_rects=arena.solid_rects,
                        knockback_px=ENEMY_KNOCKBACK,
                        invuln_time=ENEMY_INVULN_TIME,
                    )
                    if hit:
                        player.hit_targets.add(id(enemy))

        # Remove defeated enemies, roll drops, and mark cleared rooms
        had_enemies = bool(enemies)
        survivors = []
        for enemy in enemies:
            if enemy.is_alive:
                survivors.append(enemy)
            elif random.random() < HEALTH_DROP_CHANCE:
                pickups.append(HealthPickup(enemy.rect.center))
        enemies = survivors
        if had_enemies and not enemies:
            world.mark_room_cleared()
            print(f"[CLEARED] {world.current_room_id}")

        # Update projectiles & check hits
        for proj in projectiles:
            proj.update(dt, arena.solid_rects)
            if proj.is_alive and player.is_alive and proj.rect.colliderect(player.rect):
                if player.take_damage(
                    amount=proj.damage,
                    knockback_dir=proj.velocity,
                    solid_rects=arena.solid_rects,
                    knockback_px=PLAYER_KNOCKBACK,
                    invuln_time=PLAYER_INVULN_TIME,
                ):
                    proj.alive = False
        projectiles = [p for p in projectiles if p.is_alive]

        # Spike hazards (ignored while dashing with Windstep Boots)
        if player.is_alive and not player.is_dashing:
            for spike in arena.spike_rects:
                if player.rect.colliderect(spike):
                    away = pygame.Vector2(
                        player.rect.centerx - spike.centerx,
                        player.rect.centery - spike.centery,
                    )
                    player.take_damage(
                        amount=SPIKE_DAMAGE,
                        knockback_dir=away,
                        solid_rects=arena.solid_rects,
                        knockback_px=PLAYER_KNOCKBACK,
                        invuln_time=PLAYER_INVULN_TIME,
                    )
                    break

        # Update and collect health pickups
        for pickup in pickups:
            pickup.update(dt)
            pickup.try_collect(player)
        pickups = [p for p in pickups if p.is_alive]

        # Enemy contact attacks against player
        if player.is_alive:
            for enemy in enemies:
                enemy.try_contact_attack(player, arena.solid_rects)

        camera.update(player.rect, arena.width, arena.height, dt)

        screen.fill(COLOR_BG)
        arena.draw(screen, camera=camera)

        for pickup in pickups:
            pickup.draw(screen, camera=camera)
        for enemy in enemies:
            enemy.draw(screen, camera=camera)
        for proj in projectiles:
            proj.draw(screen, camera=camera)
        player.draw(screen, camera=camera)

        if SHOW_DEBUG_HITBOXES and sword_hitbox is not None:
            pygame.draw.rect(
                screen, (255, 220, 60), camera.apply_rect(sword_hitbox), width=2
            )

        # HUD
        draw_hp_bar(screen, 12, 12, player.hp, player.max_hp)
        dash_hint = "  SHIFT: Dash" if player.has_dash else ""
        hud_text = font.render(
            f"{arena.name}  |  Foes: {len(enemies)}  |  SPACE: Thrust{dash_hint}  R: Restart",
            True,
            (245, 238, 220),
        )
        screen.blit(hud_text, (12 + player.max_hp * 19 + 10, 10))

        if toast_timer > 0:
            overlay = pygame.Surface((SCREEN_WIDTH, 48), pygame.SRCALPHA)
            overlay.fill((18, 28, 34, 210))
            screen.blit(overlay, (0, SCREEN_HEIGHT - 64))
            msg = banner_font.render(toast_text, True, (180, 240, 255))
            screen.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40)))

        if not player.is_alive:
            overlay = pygame.Surface((SCREEN_WIDTH, 64), pygame.SRCALPHA)
            overlay.fill((20, 16, 14, 200))
            screen.blit(overlay, (0, SCREEN_HEIGHT // 2 - 32))
            defeated_text = banner_font.render(
                "Defeated! Press R to restart",
                True,
                (245, 220, 200),
            )
            screen.blit(
                defeated_text,
                defeated_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)),
            )

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
