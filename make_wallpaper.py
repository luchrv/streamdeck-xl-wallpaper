#!/usr/bin/env python3
"""Build a Stream Deck XL (8x4) wallpaper from a list of image paths.

Reproduces the official Stream Deck XL wallpaper template: a fixed 1537x757 px
canvas holding an 8-column x 4-row grid of square keys, edge to edge (no outer
margin), separated only by gaps. Images are placed in random order and cropped
centered (cover) to fill each key. If fewer than 32 images are given they are
repeated to fill the grid; if more, 32 are sampled at random.

Layout matches mishmanners/stream-deck-template (canvas 1537x757, key ~154px).
"""

import argparse
import random
import sys
from pathlib import Path

from PIL import Image

# --- Layout constants (Stream Deck XL wallpaper template) ------------------
COLUMNS = 8
ROWS = 4
BUTTON_COUNT = COLUMNS * ROWS  # 32

# Full wallpaper canvas the Stream Deck app expects for the XL, measured from
# the official template (mishmanners/stream-deck-template).
CANVAS_WIDTH = 1537
CANVAS_HEIGHT = 757
DEFAULT_BUTTON_SIZE = 154     # square key side in px (measured from template)
DEFAULT_BG = "#000000"        # background / gap color

VALID_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


def parse_color(value):
    """Return an RGB tuple from a hex string like '#000000'. Fail fast."""
    text = value.strip().lstrip("#")
    if len(text) != 6:
        raise ValueError(f"Invalid color '{value}'. Use hex like #000000.")
    try:
        return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise ValueError(f"Invalid color '{value}'. Use hex like #000000.") from exc


def read_paths(raw_paths):
    """Validate input paths. Return existing image paths, error on none."""
    paths = []
    for raw in raw_paths:
        path = Path(raw).expanduser()
        if not path.is_file():
            print(f"warn: skip missing file '{raw}'", file=sys.stderr)
            continue
        if path.suffix.lower() not in VALID_EXTENSIONS:
            print(f"warn: skip non-image '{raw}'", file=sys.stderr)
            continue
        paths.append(path)
    if not paths:
        raise ValueError("No valid image files given.")
    return paths


def select_32(paths, rng):
    """Return exactly 32 paths in random order (repeat if few, sample if many)."""
    if len(paths) >= BUTTON_COUNT:
        chosen = rng.sample(paths, BUTTON_COUNT)
    else:
        # Repeat the full list, then top up the remainder with random picks.
        repeats = BUTTON_COUNT // len(paths)
        remainder = BUTTON_COUNT % len(paths)
        chosen = paths * repeats + rng.sample(paths, remainder)
    rng.shuffle(chosen)
    return chosen


def crop_cover(image, size):
    """Return a new square image of side `size`, center-cropped (cover)."""
    src = image.convert("RGB")
    width, height = src.size
    scale = max(size / width, size / height)
    scaled = src.resize(
        (max(1, round(width * scale)), max(1, round(height * scale))),
        Image.LANCZOS,
    )
    scaled_w, scaled_h = scaled.size
    left = (scaled_w - size) // 2
    top = (scaled_h - size) // 2
    return scaled.crop((left, top, left + size, top + size))


def key_position(col, row, button_size, canvas_w, canvas_h):
    """Top-left px of a key using an even edge-to-edge pitch (no outer margin).

    Column 0 sits at x=0 and the last column ends exactly at the canvas edge;
    the gap between keys is whatever space is left over, distributed evenly.
    Same for rows. This reproduces the official template layout exactly.
    """
    x = round(col * (canvas_w - button_size) / (COLUMNS - 1))
    y = round(row * (canvas_h - button_size) / (ROWS - 1))
    return x, y


def build_canvas(paths, button_size, canvas_w, canvas_h, bg_color):
    """Compose the fixed-size wallpaper. Immutable inputs; returns a new Image."""
    canvas = Image.new("RGB", (canvas_w, canvas_h), bg_color)

    for index, path in enumerate(paths):
        row, col = divmod(index, COLUMNS)
        try:
            with Image.open(path) as img:
                tile = crop_cover(img, button_size)
        except OSError as exc:
            print(f"warn: cannot read '{path}': {exc}", file=sys.stderr)
            continue
        x, y = key_position(col, row, button_size, canvas_w, canvas_h)
        canvas.paste(tile, (x, y))

    return canvas


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Build a Stream Deck XL (8x4) wallpaper from image paths."
    )
    parser.add_argument("images", nargs="+", help="Paths to source images.")
    parser.add_argument("-o", "--output", default="streamdeck_wallpaper.png",
                        help="Output image path (default: %(default)s).")
    parser.add_argument("--button-size", type=int, default=DEFAULT_BUTTON_SIZE,
                        help="Square key side in px (default: %(default)s).")
    parser.add_argument("--canvas-width", type=int, default=CANVAS_WIDTH,
                        help="Wallpaper width in px (default: %(default)s).")
    parser.add_argument("--canvas-height", type=int, default=CANVAS_HEIGHT,
                        help="Wallpaper height in px (default: %(default)s).")
    parser.add_argument("--bg", default=DEFAULT_BG,
                        help="Background/gap color as hex (default: %(default)s).")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for reproducible layouts.")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    try:
        if args.button_size <= 0:
            raise ValueError("button-size must be > 0.")
        if args.canvas_width <= 0 or args.canvas_height <= 0:
            raise ValueError("canvas dimensions must be > 0.")
        # Keys are placed on an even pitch; too large a key would overlap.
        max_key = min((args.canvas_width) / COLUMNS, (args.canvas_height) / ROWS)
        if args.button_size > max_key:
            print(f"warn: button-size {args.button_size} exceeds ~{int(max_key)}px; "
                  "keys will overlap.", file=sys.stderr)
        bg_color = parse_color(args.bg)
        paths = read_paths(args.images)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    rng = random.Random(args.seed)
    chosen = select_32(paths, rng)
    canvas = build_canvas(chosen, args.button_size,
                          args.canvas_width, args.canvas_height, bg_color)

    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output)
    print(f"Wrote {canvas.width}x{canvas.height} -> {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
