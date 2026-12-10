"""Generate the web app icons (PWA + iOS home screen + favicon).

Run from the repository root:
    python apps/web/tools/make_icons.py

Source artwork: apps/desktop/assets/logo_transparent.png (the same brand logo the
desktop app uses), so every platform shows the same identity.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

WEB = Path(__file__).resolve().parents[1]
REPO = WEB.parents[1]
LOGO = REPO / "apps" / "desktop" / "assets" / "logo_transparent.png"
ICONS = WEB / "icons"
BRAND = (14, 124, 107, 255)  # #0E7C6B

SIZES = {
    "icon-192.png": (192, "any"),
    "icon-512.png": (512, "any"),
    "icon-maskable-512.png": (512, "maskable"),
    "apple-touch-icon.png": (180, "maskable"),
    "favicon-32.png": (32, "any"),
}


def _square(image: Image.Image) -> Image.Image:
    image = image.convert("RGBA")
    side = min(image.size)
    left = (image.width - side) // 2
    top = (image.height - side) // 2
    return image.crop((left, top, left + side, top + side))


def main() -> int:
    if not LOGO.is_file():
        raise SystemExit(f"Missing logo: {LOGO}")
    ICONS.mkdir(parents=True, exist_ok=True)
    with Image.open(LOGO) as raw:
        logo = _square(raw)

        for name, (size, purpose) in SIZES.items():
            if purpose == "maskable":
                # Keep the artwork inside the 80% safe zone and fill the rest
                # with the brand colour so Android/iOS can mask it freely.
                canvas = Image.new("RGBA", (size, size), BRAND)
                inner = int(size * 0.68)
                art = logo.resize((inner, inner), Image.LANCZOS)
                offset = (size - inner) // 2
                canvas.paste(art, (offset, offset), art)
                canvas.save(ICONS / name, format="PNG", optimize=True)
            else:
                logo.resize((size, size), Image.LANCZOS).save(
                    ICONS / name, format="PNG", optimize=True
                )
            print(f"  icons/{name} ({size}x{size}, {purpose})")
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
