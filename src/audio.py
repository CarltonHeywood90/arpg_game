"""Crash-safe audio manager for loading user-supplied SFX and music files.

Drop audio files into:
    assets/audio/sfx/<filename>      (.wav, .ogg, or .mp3)
    assets/audio/music/<filename>    (.ogg, .mp3, or .wav)

Missing files or a headless/unavailable audio device fail silently so the game
never crashes.
"""

from __future__ import annotations

from pathlib import Path
import pygame

try:
    from settings import ASSET_ROOT, AUDIO_DIR, MUSIC_DIR, SFX_DIR
except ImportError:
    ASSET_ROOT = Path(__file__).resolve().parent.parent / "assets"
    AUDIO_DIR = ASSET_ROOT / "audio"
    SFX_DIR = AUDIO_DIR / "sfx"
    MUSIC_DIR = AUDIO_DIR / "music"

SFX_EXTENSIONS = (".wav", ".ogg", ".mp3")
MUSIC_EXTENSIONS = (".ogg", ".mp3", ".wav")

DEFAULT_SFX_FILES: dict[str, str] = {
    "sword_swing": "sword_swing",
    "enemy_hit": "enemy_hit",
    "player_hit": "player_hit",
    "dash": "dash",
    "parry": "parry",
    "chakram_throw": "chakram_throw",
    "brazier_lit": "brazier_lit",
    "pickup": "pickup",
    "relic": "relic",
    "door": "door",
    "defeat": "defeat",
    "victory": "victory",
}

DEFAULT_MUSIC_FILES: dict[str, str] = {
    "courtyard": "8Bit_Ionian_Loop",
    "ironwood": "8Bit_Dorian_Loop",
    "bastion": "8Bit_Aeolian_Loop",
    "forge": "8Bit_Mixolydian_Loop",
    "boss": "8Bit_Lyidan_Loop",
}

ROOM_MUSIC_TRACKS: dict[str, str] = {
    "courtyard": "courtyard",
    "north_yard": "courtyard",
    "ironwood_entry": "ironwood",
    "briar_hollow": "ironwood",
    "ironwood_sanctum": "ironwood",
    "spike_gauntlet": "ironwood",
    "ironwood_overlook": "ironwood",
    "bastion_gate": "bastion",
    "bastion_hall": "bastion",
    "bastion_vault": "bastion",
    "forge_gate": "forge",
    "cinder_hall": "forge",
    "magma_bridge": "forge",
    "forge_core": "boss",
}


def _find_audio_file(
    directory: Path,
    stem_or_name: str,
    extensions: tuple[str, ...],
) -> Path | None:
    """Resolve an audio file by exact name or stem across supported extensions."""
    candidate = directory / stem_or_name
    if candidate.is_file():
        return candidate
    if candidate.suffix:
        return None
    for ext in extensions:
        path = directory / f"{stem_or_name}{ext}"
        if path.is_file():
            return path
    return None


class AudioManager:
    """Lightweight, crash-safe SFX and streaming music manager."""

    def __init__(
        self,
        sfx_dir: Path = SFX_DIR,
        music_dir: Path = MUSIC_DIR,
        sfx_volume: float = 0.7,
        music_volume: float = 0.45,
        sfx_files: dict[str, str] | None = None,
        music_files: dict[str, str] | None = None,
    ) -> None:
        self.sfx_dir = Path(sfx_dir)
        self.music_dir = Path(music_dir)
        self.sfx_volume = max(0.0, min(1.0, sfx_volume))
        self.music_volume = max(0.0, min(1.0, music_volume))
        self.muted = False
        self.available = False

        self._sfx_map = dict(DEFAULT_SFX_FILES if sfx_files is None else sfx_files)
        self._music_map = dict(
            DEFAULT_MUSIC_FILES if music_files is None else music_files
        )
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._current_track: str | None = None

        self._init_mixer()
        if self.available:
            self._preload_sfx()

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.available = True
            pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
        except pygame.error as exc:
            self.available = False
            print(f"[AUDIO] Mixer unavailable, running silently: {exc}")

    def _preload_sfx(self) -> None:
        for key, filename in self._sfx_map.items():
            path = _find_audio_file(self.sfx_dir, filename, SFX_EXTENSIONS)
            if path is None:
                continue
            try:
                sound = pygame.mixer.Sound(str(path))
                sound.set_volume(self.sfx_volume)
                self._sounds[key] = sound
            except pygame.error as exc:
                print(f"[AUDIO] Could not load SFX '{key}' ({path.name}): {exc}")

    def play_sfx(self, name: str, volume: float | None = None) -> bool:
        """Play a loaded sound effect by key. Returns True if playback started."""
        if not self.available or self.muted:
            return False
        sound = self._sounds.get(name)
        if sound is None:
            return False
        try:
            level = self.sfx_volume if volume is None else max(0.0, min(1.0, volume))
            sound.set_volume(level)
            sound.play()
            return True
        except pygame.error:
            return False

    def play_music(self, track: str, loop: int = -1) -> bool:
        """Stream a music track by key. Skips reload if the same track is active."""
        if not self.available:
            return False
        if track == self._current_track:
            return True

        filename = self._music_map.get(track, track)
        path = _find_audio_file(self.music_dir, filename, MUSIC_EXTENSIONS)
        if path is None:
            self.stop_music()
            return False

        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
            pygame.mixer.music.play(loops=loop)
            self._current_track = track
            return True
        except pygame.error as exc:
            print(f"[AUDIO] Could not play music '{track}' ({path.name}): {exc}")
            self._current_track = None
            return False

    def stop_music(self) -> None:
        """Stop any currently playing music track."""
        self._current_track = None
        if not self.available:
            return
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    def toggle_mute(self) -> bool:
        """Toggle mute state for SFX and music. Returns the new muted state."""
        self.muted = not self.muted
        if self.available:
            try:
                pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
            except pygame.error:
                pass
        return self.muted

    def play_room_music(self, room_id: str) -> bool:
        """Play the default music track mapped to a room ID."""
        track = ROOM_MUSIC_TRACKS.get(room_id)
        if track is None:
            return False
        return self.play_music(track)