"""Regenerate every logo asset from the supplied background-free source image.

The source PNG is kept as ``assets/logo_source.png`` so this stays repeatable.
The generated assets are used by the Qt window, the portable folder and the
Windows executable icon.

Usage:
    py -3.12 build/make_logo_assets.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
CANVAS = 512

SOURCE_CANDIDATES = (
    "logo_source.png",
    "logo_transparent.png",
    "logo.png",
    "logo.jpg",
)


def load_source() -> Image.Image:
    for name in SOURCE_CANDIDATES:
        path = ASSETS / name
        if path.is_file():
            return Image.open(path).convert("RGBA")
    raise SystemExit(f"No logo source found in {ASSETS}")


def trim_and_square(source: Image.Image) -> Image.Image:
    """Crop to the visible mark, add breathing room and centre on a square."""
    alpha = source.getchannel("A")
    bbox = alpha.getbbox() or (0, 0, source.width, source.height)
    left, top, right, bottom = bbox

    visible = max(right - left, bottom - top)
    padding = max(8, int(visible * 0.10))
    left = max(0, left - padding)
    top = max(0, top - padding)
    right = min(source.width, right + padding)
    bottom = min(source.height, bottom + padding)

    cropped = source.crop((left, top, right, bottom))
    side = max(cropped.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(
        cropped,
        ((side - cropped.width) // 2, (side - cropped.height) // 2),
    )
    return square.resize((CANVAS, CANVAS), Image.Resampling.LANCZOS)


def main() -> int:
    logo = trim_and_square(load_source())

    for name in ("logo.png", "logo_transparent.png"):
        logo.save(ASSETS / name, format="PNG")

    with Image.new("RGB", (CANVAS, CANVAS), "white") as background:
        background.paste(logo, mask=logo.getchannel("A"))
        background.save(ASSETS / "logo.jpg", format="JPEG", quality=95, subsampling=0)

    logo.save(
        ASSETS / "app.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )

    print(f"Regenerated logo assets in {ASSETS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
