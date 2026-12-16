from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw

TILE_SIZE = 48

# Base 4x4 grid layout shared by walk/idle character & enemy sheets:
# (pose_filename, (left_pct, top_pct, right_pct, bottom_pct))
CHARACTER_GRID: dict[str, tuple[float, float, float, float]] = {
    # Row 1: FRONT (4 columns)
    "front_idle.png": (0.145, 0.085, 0.275, 0.275),
    "front_step1.png": (0.330, 0.085, 0.460, 0.275),
    "front_step2.png": (0.515, 0.085, 0.645, 0.275),
    "front_step3.png": (0.700, 0.085, 0.830, 0.275),
    # Row 2: BACK (4 columns)
    "back_idle.png": (0.145, 0.295, 0.275, 0.485),
    "back_step1.png": (0.330, 0.295, 0.460, 0.485),
    "back_step2.png": (0.515, 0.295, 0.645, 0.485),
    "back_step3.png": (0.700, 0.295, 0.830, 0.485),
    # Row 3: LEFT (4 columns)
    "left_idle.png": (0.145, 0.505, 0.275, 0.695),
    "left_step1.png": (0.330, 0.505, 0.460, 0.695),
    "left_step2.png": (0.515, 0.505, 0.645, 0.695),
    "left_step3.png": (0.700, 0.505, 0.830, 0.695),
    # Row 4: RIGHT (4 columns)
    "right_idle.png": (0.145, 0.715, 0.275, 0.905),
    "right_step1.png": (0.330, 0.715, 0.460, 0.905),
    "right_step2.png": (0.515, 0.715, 0.645, 0.905),
    "right_step3.png": (0.700, 0.715, 0.830, 0.905),
}

# 4x3 grid layout for the 4-direction sword thrust sheet
THRUST_GRID: dict[str, tuple[float, float, float, float]] = {
    # Row 1: FRONT (3 columns)
    "front_thrust1.png": (0.160, 0.085, 0.320, 0.275),
    "front_thrust2.png": (0.415, 0.085, 0.575, 0.275),
    "front_thrust3.png": (0.670, 0.085, 0.830, 0.275),
    # Row 2: BACK (3 columns)
    "back_thrust1.png": (0.160, 0.295, 0.320, 0.485),
    "back_thrust2.png": (0.415, 0.295, 0.575, 0.485),
    "back_thrust3.png": (0.670, 0.295, 0.830, 0.485),
    # Row 3: LEFT (3 columns)
    "left_thrust1.png": (0.160, 0.505, 0.320, 0.695),
    "left_thrust2.png": (0.415, 0.505, 0.575, 0.695),
    "left_thrust3.png": (0.670, 0.505, 0.830, 0.695),
    # Row 4: RIGHT (3 columns)
    "right_thrust1.png": (0.160, 0.715, 0.320, 0.905),
    "right_thrust2.png": (0.415, 0.715, 0.575, 0.905),
    "right_thrust3.png": (0.670, 0.715, 0.830, 0.905),
}

TILESET_CROPS: dict[str, tuple[float, float, float, float]] = {
    # Top-left dirt tile (first cell under DIRT ARENA GROUND)
    "assets/tiles/dirt.png": (0.022, 0.055, 0.132, 0.165),
    # Top-left wooden palisade segment (first cell under WOODEN PALISADE WALLS)
    "assets/tiles/stockade.png": (0.022, 0.340, 0.132, 0.450),
}


def build_character_crops(
    output_dir: str,
    grid: dict[str, tuple[float, float, float, float]] = CHARACTER_GRID,
) -> dict[str, tuple[float, float, float, float]]:
    """Maps a sprite grid dictionary into a target sprite directory."""
    base = Path(output_dir)
    return {str(base / filename): box for filename, box in grid.items()}


def _color_close(
    c1: tuple[int, int, int, int],
    c2: tuple[int, int, int, int],
    tolerance: int,
) -> bool:
    return (
        abs(c1[0] - c2[0]) <= tolerance
        and abs(c1[1] - c2[1]) <= tolerance
        and abs(c1[2] - c2[2]) <= tolerance
    )


def remove_edge_background(img: Image.Image, tolerance: int = 28) -> Image.Image:
    """Flood-fills background connected to the four corners and sets alpha to 0."""
    rgba = img.convert("RGBA")
    width, height = rgba.size
    pixels = rgba.load()

    seeds = [
        (0, 0),
        (width - 1, 0),
        (0, height - 1),
        (width - 1, height - 1),
    ]
    anchor_tl = pixels[0, 0]
    anchor_tr = pixels[width - 1, 0]

    visited: set[tuple[int, int]] = set()
    queue: deque[tuple[int, int]] = deque()

    for sx, sy in seeds:
        if (sx, sy) not in visited:
            visited.add((sx, sy))
            queue.append((sx, sy))

    while queue:
        x, y = queue.popleft()
        current = pixels[x, y]
        if _color_close(current, anchor_tl, tolerance) or _color_close(
            current, anchor_tr, tolerance
        ):
            pixels[x, y] = (current[0], current[1], current[2], 0)
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append((nx, ny))

    return rgba


def save_preview(
    source_path: Path,
    crops: dict[str, tuple[float, float, float, float]],
    preview_out: Path,
) -> None:
    img = Image.open(source_path).convert("RGB")
    w, h = img.size
    draw = ImageDraw.Draw(img)

    for out_name, (l_pct, t_pct, r_pct, b_pct) in crops.items():
        box = (int(l_pct * w), int(t_pct * h), int(r_pct * w), int(b_pct * h))
        draw.rectangle(box, outline=(255, 50, 50), width=3)
        label = Path(out_name).stem
        draw.text((box[0] + 4, box[1] + 2), label, fill=(255, 255, 0))

    preview_out.parent.mkdir(parents=True, exist_ok=True)
    img.save(preview_out)
    print(f"Saved preview: {preview_out}")


def process_sheet(
    source_path: Path,
    crops: dict[str, tuple[float, float, float, float]],
    clean_bg: bool = True,
    tolerance: int = 28,
) -> None:
    if not source_path.exists():
        print(f"Missing source image: {source_path}")
        return

    base_img = Image.open(source_path).convert("RGBA")
    w, h = base_img.size

    for out_file, (l_pct, t_pct, r_pct, b_pct) in crops.items():
        box = (
            max(0, int(l_pct * w)),
            max(0, int(t_pct * h)),
            min(w, int(r_pct * w)),
            min(h, int(b_pct * h)),
        )
        cropped = base_img.crop(box)
        if clean_bg:
            cropped = remove_edge_background(cropped, tolerance=tolerance)

        resized = cropped.resize((TILE_SIZE, TILE_SIZE), Image.Resampling.NEAREST)
        out_path = Path(out_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        resized.save(out_path)
        print(f"Exported: {out_path}")


def main() -> None:
    raw_dir = Path("raw_sheets")

    # (source_filename, crops_dict, clean_bg)
    jobs = [
        (
            "character_sheet.jpg",
            build_character_crops("assets/sprites/player", CHARACTER_GRID),
            True,
        ),
        (
            "thrust_sheet.jpg",
            build_character_crops("assets/sprites/player", THRUST_GRID),
            True,
        ),
        (
            "enemy_sheet.jpg",
            build_character_crops("assets/sprites/enemy", CHARACTER_GRID),
            True,
        ),
        (
            "arena_tileset.jpg",
            TILESET_CROPS,
            False,
        ),
    ]

    for filename, crops, clean_bg in jobs:
        source_path = raw_dir / filename
        if source_path.exists():
            preview_path = raw_dir / f"{source_path.stem}_preview.png"
            save_preview(source_path, crops, preview_path)
            process_sheet(source_path, crops, clean_bg=clean_bg, tolerance=28)
        else:
            print(f"Skipped (not found): {source_path}")


if __name__ == "__main__":
    main()