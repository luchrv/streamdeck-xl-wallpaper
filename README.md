# make-wallpaper-streamdeck-32

Build a Stream Deck XL (8×4, 32 keys) wallpaper from a list of image paths.
Images are placed in random order and cropped centered (cover) to fill each
square key. The output reproduces the official Stream Deck XL wallpaper
template: a fixed **1537×757 px** canvas, square keys laid **edge to edge**
(no outer margin), separated only by gaps.

Layout measured from the community template
[mishmanners/stream-deck-template](https://github.com/mishmanners/stream-deck-template)
(canvas 1537×757, key ≈154px, gaps ≈43px horizontal / 47px vertical).

## Requirements

- Python 3.8+
- [Pillow](https://pypi.org/project/Pillow/)

## Setup

The recommended way is an isolated virtual environment (avoids the
`externally-managed-environment` error on modern macOS / Linux):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Verify the install:

```bash
.venv/bin/python -c "import PIL; print('pillow', PIL.__version__)"
```

## Usage

```bash
.venv/bin/python make_wallpaper.py IMAGE [IMAGE ...] [options]
```

Example:

```bash
.venv/bin/python make_wallpaper.py photos/*.png -o wallpaper.png
```

### Options

| Flag              | Default                    | Description                                        |
| ----------------- | -------------------------- | -------------------------------------------------- |
| `images`          | — (required)               | One or more source image paths.                    |
| `-o, --output`    | `streamdeck_wallpaper.png` | Output image path.                                 |
| `--button-size`   | `154`                      | Square key side in px (measured from template).    |
| `--canvas-width`  | `1537`                     | Wallpaper width in px (XL template).               |
| `--canvas-height` | `757`                      | Wallpaper height in px (XL template).              |
| `--bg`            | `#000000`                  | Background / gap color, hex.                        |
| `--seed`          | none                       | Random seed for a reproducible layout.             |

### Behavior

- **Grid:** 8 columns × 4 rows = 32 keys.
- **Canvas:** fixed `1537×757` px — the size the Stream Deck app expects for
  the XL wallpaper. Keys sit on an even pitch: column 0 starts at `x=0` and the
  last column ends exactly at the canvas edge, so there is **no outer margin**;
  the leftover space becomes the gaps between keys.
- **Image count:** fewer than 32 images are repeated to fill the grid; more
  than 32 are randomly sampled down to 32. Order is always randomized.
- **Fit:** each key is filled with a center crop (cover), no distortion.
- Missing files and non-images are skipped with a warning; the run aborts only
  if no valid image remains.
- Supported extensions: `.png .jpg .jpeg .bmp .gif .webp`.

## Testing

### 1. Generate throwaway test images

Create a few images of different sizes and colors to exercise the cover crop
and the repeat-to-fill logic:

```bash
mkdir -p /tmp/sd-test/imgs
.venv/bin/python - <<'PY'
from PIL import Image
d = "/tmp/sd-test/imgs"
specs = [
    ("a", (400, 200), (220, 30, 30)),
    ("b", (200, 400), (30, 220, 30)),
    ("c", (300, 300), (30, 30, 220)),
    ("d", (500, 300), (220, 220, 30)),
    ("e", (250, 250), (200, 30, 200)),
]
for name, size, color in specs:
    Image.new("RGB", size, color).save(f"{d}/{name}.png")
print("created:", sorted(__import__("os").listdir(d)))
PY
```

### 2. Run and check the output size

```bash
.venv/bin/python make_wallpaper.py /tmp/sd-test/imgs/*.png --seed 42 -o /tmp/sd-test/out.png
```

Expected output:

```
Wrote 1537x757 -> /tmp/sd-test/out.png
```

`1537×757` is the exact Stream Deck XL wallpaper canvas.

### 3. Inspect the result

Open `/tmp/sd-test/out.png`. You should see an 8×4 grid of square, undistorted
tiles (5 source images repeated to fill 32 slots) on a black background, keys
touching the top/bottom/left/right edges with even gaps between them.

### 4. Edge cases worth checking

```bash
# More than 32 images -> sampled down to 32 (add enough images to /tmp/sd-test/imgs first)
.venv/bin/python make_wallpaper.py /tmp/sd-test/imgs/*.png -o /tmp/sd-test/many.png

# Reproducibility: same seed -> identical layout
.venv/bin/python make_wallpaper.py /tmp/sd-test/imgs/*.png --seed 7 -o /tmp/sd-test/s1.png
.venv/bin/python make_wallpaper.py /tmp/sd-test/imgs/*.png --seed 7 -o /tmp/sd-test/s2.png
cmp /tmp/sd-test/s1.png /tmp/sd-test/s2.png && echo "identical (OK)"

# Wider gaps: smaller keys on the same canvas
.venv/bin/python make_wallpaper.py /tmp/sd-test/imgs/*.png --button-size 130 -o /tmp/sd-test/wide-gaps.png

# Custom look: white gaps
.venv/bin/python make_wallpaper.py /tmp/sd-test/imgs/*.png --bg "#ffffff" -o /tmp/sd-test/white.png

# Error path: no valid images -> exits 1 with an error message
.venv/bin/python make_wallpaper.py does-not-exist.png; echo "exit: $?"
```

## Notes

- The canvas size and key layout are measured from the official XL wallpaper
  template. Keys are square (`~154px`) with gaps of `~43px` (horizontal) and
  `~47px` (vertical) — the gaps differ per axis because the fixed 1537×757
  canvas is not a perfect multiple of the key pitch.
- Lowering `--button-size` keeps the canvas fixed and widens the gaps; the keys
  stay centered on the same even pitch.

Sources:
- [mishmanners/stream-deck-template](https://github.com/mishmanners/stream-deck-template)
- [Elgato Stream Deck XL — Technical Specifications](https://help.elgato.com/hc/en-us/articles/18170516758157-Elgato-Stream-Deck-XL-Technical-Specifications)
