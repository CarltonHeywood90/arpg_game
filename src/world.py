import json
from pathlib import Path
from typing import Any
import pygame
from arena import Arena
from enemies import BoarCharger, BriarSpitter, CinderImp, CrossbowSentry, ForgeWarden, ShieldGuard
from enemy import Enemy
from settings import ROOMS_DIR, TILE_SIZE

_ENEMY_FACTORY = {
    "goblin": Enemy,
    "briar_spitter": BriarSpitter,
    "boar_charger": BoarCharger,
    "crossbow_sentry": CrossbowSentry,
    "shield_guard": ShieldGuard,
    "cinder_imp": CinderImp,
    "forge_warden": ForgeWarden,
}


class World:
    """Loads JSON rooms, persists cleared rooms & relic flags, and resolves exits."""

    def __init__(self, rooms_dir: Path = ROOMS_DIR):
        self.rooms_dir = rooms_dir
        self.flags: set[str] = set()
        self.cleared_rooms: set[str] = set()
        self.current_room_id: str = ""
        self.transition_cooldown = 0.0

    def reset(self) -> None:
        self.flags.clear()
        self.cleared_rooms.clear()
        self.current_room_id = ""
        self.transition_cooldown = 0.0

    def mark_room_cleared(self, room_id: str | None = None) -> None:
        target = room_id or self.current_room_id
        if target:
            self.cleared_rooms.add(target)

    def load_room(self, room_id: str) -> tuple[Arena, list[Enemy], dict[str, Any]]:
        room_path = self.rooms_dir / f"{room_id}.json"
        data: dict[str, Any] = json.loads(room_path.read_text(encoding="utf-8"))

        relic_data = data.get("relic")
        if relic_data and relic_data["id"] in self.flags:
            relic_data = None

        arena = Arena(
            layout=data["layout"],
            doors=data.get("doors", []),
            relic=relic_data,
            name=data.get("name", room_id),
        )
        enemies = (
            []
            if room_id in self.cleared_rooms
            else self._spawn_enemies(data.get("enemies", []))
        )
        self.current_room_id = room_id
        self.transition_cooldown = 0.25
        return arena, enemies, data

    def _spawn_enemies(self, spawn_defs: list[dict[str, Any]]) -> list[Enemy]:
        enemies: list[Enemy] = []
        for entry in spawn_defs:
            col, row = entry["tile"]
            cls = _ENEMY_FACTORY.get(entry.get("type", "goblin"), Enemy)
            enemies.append(cls(col * TILE_SIZE, row * TILE_SIZE))
        return enemies

    def update(self, dt: float) -> None:
        if self.transition_cooldown > 0:
            self.transition_cooldown = max(0.0, self.transition_cooldown - dt)

    def check_door_transition(
        self,
        arena: Arena,
        player_rect: pygame.Rect,
    ) -> tuple[str, tuple[int, int]] | None:
        if self.transition_cooldown > 0:
            return None

        for door in arena.door_triggers:
            if player_rect.colliderect(door["rect"]):
                return door["target_room"], door["target_spawn"]
        return None
