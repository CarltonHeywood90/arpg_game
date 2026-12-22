import asyncio
import random
import sys
import pygame
from camera import Camera
from enemies import EmberBolt, ShieldGuard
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
    PARRY_STUN_TIME,
    PLAYER_INVULN_TIME,
    PLAYER_KNOCKBACK,
    REFLECT_SPEED_MULT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHOW_DEBUG_HITBOXES,
    SPIKE_DAMAGE,
    START_ROOM,
    TILE_SIZE,
)
from world import World
from chakram import EmberChakram
from brazier_hook import load_braziers, update_braziers
from main_world3_patch import (
    draw_victory_banner,
    handle_forge_warden_defeat,
    is_north_door_unlocked,
)
from audio import AudioManager

def draw_hp_bar(surface: pygame.Surface, x: int, y: int, hp: int, max_hp: int) -> None:
    """Draw a compact segmented pixel-style HP bar."""
    seg_w, seg_h, gap = 16, 12, 3
    for i in range(max_hp):
        seg_rect = pygame.Rect(x + i * (seg_w + gap), y, seg_w, seg_h)
        fill_color = (205, 58, 52) if i < hp else (58, 42, 38)
        pygame.draw.rect(surface, fill_color, seg_rect, border_radius=2)
        pygame.draw.rect(surface, (235, 224, 198), seg_rect, width=1, border_radius=2)


async def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Training Arena - Ironwood & Sunken Bastion")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 24)
    banner_font = pygame.font.Font(None, 32)

    world = World()
    camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
    arena, enemies, room_data = world.load_room(START_ROOM)
    audio = AudioManager()
    audio.play_room_music(START_ROOM)
    
    player = Player(*arena.player_spawn)
    pickups: list[HealthPickup] = []
    projectiles: list[Projectile] = []
    active_chakram: EmberChakram | None = None
    braziers = load_braziers(room_data, TILE_SIZE)
    victory_flag = False
    toast_text = ""
    toast_timer = 0.0
    camera.snap_to(player.rect, arena.width, arena.height)

    is_web = sys.platform == "emscripten"
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        if toast_timer > 0:
            toast_timer = max(0.0, toast_timer - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE and not is_web:
                    running = False
                elif event.key == pygame.K_m:
                    muted = audio.toggle_mute()
                    toast_text = "Audio muted" if muted else "Audio unmuted"
                    toast_timer = 1.5
                elif event.key == pygame.K_SPACE and player.is_alive:
                    player.start_thrust()
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT) and player.is_alive:
                    player.start_dash()
                elif event.key in (pygame.K_e, pygame.K_k) and player.is_alive:
                    player.start_parry()
                elif event.key in (pygame.K_f, pygame.K_j) and player.is_alive:
                    thrown = player.throw_chakram(active_chakram)
                    if thrown is not None:
                        active_chakram = thrown
                elif event.key == pygame.K_r:
                    world.reset()
                    arena, enemies, room_data = world.load_room(START_ROOM)
                    audio.play_room_music(START_ROOM)
                    player = Player(*arena.player_spawn)
                    pickups.clear()
                    projectiles.clear()
                    active_chakram = None
                    braziers = load_braziers(room_data, TILE_SIZE)
                    victory_flag = False
                    toast_timer = 0.0
                    camera.snap_to(player.rect, arena.width, arena.height)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and player.is_alive:
                player.start_parry()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 2 and player.is_alive:
                thrown = player.throw_chakram(active_chakram)
                if thrown is not None:
                    active_chakram = thrown

        world.update(dt)
        player.update(dt, arena.solid_rects)

        # Doorway transition between rooms
        if player.is_alive:
            transition = world.check_door_transition(arena, player.rect)
            if (
                transition is not None
                and world.current_room_id == "cinder_hall"
                and transition[0] == "magma_bridge"
                and not is_north_door_unlocked(room_data, braziers)
            ):
                transition = None
            if transition is not None:
                target_room, target_spawn = transition
                audio.play_sfx("door")
                arena, enemies, room_data = world.load_room(target_room)
                audio.play_room_music(target_room)
                player.set_position(*target_spawn)
                player.hit_targets.clear()
                pickups.clear()
                projectiles.clear()
                active_chakram = None
                braziers = load_braziers(room_data, TILE_SIZE)
                camera.snap_to(player.rect, arena.width, arena.height)
                print(f"[ROOM] Entered {arena.name} ({target_room})")
                

        # Relic pickups (Windstep Boots / Aegis Buckler)
        if player.is_alive and arena.relic is not None and player.rect.colliderect(arena.relic["rect"]):
            relic_id = arena.relic["id"]
            relic_name = arena.relic["name"]
            world.flags.add(relic_id)
            if relic_id == "boots":
                player.has_dash = True
                toast_text = f"Earned {relic_name}! Press SHIFT to dash"
            elif relic_id == "buckler":
                player.has_parry = True
                toast_text = f"Earned {relic_name}! Press E / Right-Click to parry"
            elif relic_id == "chakram":
                player.has_chakram = True
                toast_text = f"Earned {relic_name}! Press F / J to throw"
            arena.relic = None
            toast_timer = 3.8
            print(f"[RELIC] Obtained {relic_name} ({relic_id})")

        # Enemy updates (paused while player defeated)
        if player.is_alive:
            for enemy in enemies:
                enemy.update(dt, player.rect, arena.solid_rects, projectiles)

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

        # Projectiles: parry reflection, player hit, reflected enemy hit
        parry_rect = player.get_parry_rect()
        for proj in projectiles:
            proj.update(dt, arena.solid_rects)
            if not proj.is_alive:
                continue

            if proj.owner == "enemy":
                if parry_rect is not None and proj.rect.colliderect(parry_rect):
                    if isinstance(proj, EmberBolt):
                        proj.reflect()
                    else:
                        proj.owner = "player"
                        proj.velocity = -proj.velocity * REFLECT_SPEED_MULT
                        proj.color = (118, 240, 255)
                        proj.remaining = 3.0
                    print("[PARRY] Reflected projectile!")
                elif player.is_alive and proj.rect.colliderect(player.rect):
                    if player.take_damage(
                        amount=proj.damage,
                        knockback_dir=proj.velocity,
                        solid_rects=arena.solid_rects,
                        knockback_px=PLAYER_KNOCKBACK,
                        invuln_time=PLAYER_INVULN_TIME,
                    ):
                        proj.alive = False
            else:
                for enemy in enemies:
                    if proj.rect.colliderect(enemy.rect):
                        if isinstance(enemy, ShieldGuard):
                            enemy.stun(PARRY_STUN_TIME)
                            hit = enemy.take_damage(
                                amount=1,
                                knockback_dir=proj.velocity,
                                solid_rects=arena.solid_rects,
                                knockback_px=ENEMY_KNOCKBACK,
                                invuln_time=ENEMY_INVULN_TIME,
                                bypass_shield=True,
                            )
                        else:
                            hit = enemy.take_damage(
                                amount=1,
                                knockback_dir=proj.velocity,
                                solid_rects=arena.solid_rects,
                                knockback_px=ENEMY_KNOCKBACK,
                                invuln_time=ENEMY_INVULN_TIME,
                            )
                        if hit:
                            proj.alive = False
                            break
        projectiles = [p for p in projectiles if p.is_alive]

        if active_chakram is not None:
            active_chakram.update(dt, player.rect, arena.solid_rects)
            if active_chakram.is_alive:
                for enemy in enemies:
                    if id(enemy) not in active_chakram.hit_set and active_chakram.rect.colliderect(enemy.rect):
                        hit = enemy.take_damage(
                            amount=active_chakram.damage,
                            knockback_dir=active_chakram.velocity,
                            solid_rects=arena.solid_rects,
                            knockback_px=ENEMY_KNOCKBACK,
                            invuln_time=ENEMY_INVULN_TIME,
                        )
                        if hit:
                            active_chakram.hit_set.add(id(enemy))
            else:
                active_chakram = None

        update_braziers(braziers, active_chakram)

        # Melee parry stagger & enemy contact attacks
        if player.is_alive:
            for enemy in enemies:
                if parry_rect is not None and enemy.rect.colliderect(parry_rect) and hasattr(enemy, "stun"):
                    enemy.stun(PARRY_STUN_TIME)
                    enemy.attack_cooldown_timer = max(enemy.attack_cooldown_timer, 0.8)
                    print(f"[PARRY] Staggered {enemy.__class__.__name__}!")
                elif not player.is_parrying:
                    enemy.try_contact_attack(player, arena.solid_rects)

        victory_flag, victory_toast = handle_forge_warden_defeat(
            enemies,
            victory_flag,
        )
        if victory_toast is not None:
            toast_text = victory_toast
            toast_timer = 4.0
            world.flags.add(room_data.get("victory_flag", "ashen_forge_cleared"))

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

        camera.update(player.rect, arena.width, arena.height, dt)

        screen.fill(COLOR_BG)
        arena.draw(screen, camera=camera)
        for brazier in braziers:
            brazier.draw(screen, camera=camera, time_sec=pygame.time.get_ticks() / 1000.0)

        for pickup in pickups:
            pickup.draw(screen, camera=camera)
        for enemy in enemies:
            enemy.draw(screen, camera=camera)
        for proj in projectiles:
            proj.draw(screen, camera=camera)
        if active_chakram is not None:
            active_chakram.draw(screen, camera=camera)
        player.draw(screen, camera=camera)

        if SHOW_DEBUG_HITBOXES and sword_hitbox is not None:
            pygame.draw.rect(
                screen, (255, 220, 60), camera.apply_rect(sword_hitbox), width=2
            )

        # HUD
        draw_hp_bar(screen, 16, 16, player.hp, player.max_hp)
        room_label = font.render(arena.name, True, (235, 224, 198))
        screen.blit(room_label, (16, 36))
        draw_victory_banner(screen, font, victory_flag)

        if toast_timer > 0 and toast_text:
            toast_surf = font.render(toast_text, True, (255, 232, 140))
            toast_rect = toast_surf.get_rect(center=(SCREEN_WIDTH // 2, 48))
            bg_rect = toast_rect.inflate(18, 10)
            pygame.draw.rect(screen, (28, 22, 18), bg_rect, border_radius=4)
            pygame.draw.rect(screen, (245, 214, 108), bg_rect, width=1, border_radius=4)
            screen.blit(toast_surf, toast_rect)

        if not player.is_alive:
            banner = banner_font.render("Defeated - Press R to Restart", True, (255, 214, 200))
            banner_rect = banner.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            bg_rect = banner_rect.inflate(28, 18)
            pygame.draw.rect(screen, (32, 18, 18), bg_rect, border_radius=6)
            pygame.draw.rect(screen, (205, 58, 52), bg_rect, width=2, border_radius=6)
            screen.blit(banner, banner_rect)

        pygame.display.flip()
        await asyncio.sleep(0)

    if not is_web:
        pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
