"""Generate the iOS app icon (1024x1024) from the shared brand logo.

Run from the repository root:
    python apps/ios/tools/make_icon.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

IOS = Path(__file__).resolve().parents[1]
REPO = IOS.parents[1]
LOGO = REPO / "apps" / "desktop" / "assets" / "logo_transparent.png"
TARGET = IOS / "LinkToClip" / "Resources" / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-1024.png"
BRAND = (14, 124, 107, 255)


def main() -> int:
    if not LOGO.is_file():
        raise SystemExit(f"Missing logo: {LOGO}")
    TARGET.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(LOGO) as raw:
        logo = raw.convert("RGBA")
        side = min(logo.size)
        left = (logo.width - side) // 2
        top = (logo.height - side) // 2
        logo = logo.crop((left, top, left + side, top + side))

        canvas = Image.new("RGBA", (1024, 1024), BRAND)
        inner = int(1024 * 0.72)
        art = logo.resize((inner, inner), Image.LANCZOS)
        offset = (1024 - inner) // 2
        canvas.paste(art, (offset, offset), art)
        canvas.convert("RGB").save(TARGET, format="PNG", optimize=True)

    print(f"  {TARGET.relative_to(REPO)} (1024x1024)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
