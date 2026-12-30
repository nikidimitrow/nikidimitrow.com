#!/usr/bin/env python3
"""Generate optimized logo variants, favicons, and 1200x630 OG image (og-en.svg/.png)."""

import base64
import sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
IMAGES_DIR = ROOT / "assets" / "images"
SRC_LOGO = IMAGES_DIR / "logo.png"


def generate_icons() -> None:
    img = Image.open(SRC_LOGO).convert("RGBA")

    # 2x of 38px display size = 76px (preserve aspect ratio)
    w, h = img.size
    target_h = 76
    target_w = round(w * (target_h / h))
    logo_76 = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    logo_76.save(IMAGES_DIR / "logo-76.png", format="PNG", optimize=True)
    logo_76.save(IMAGES_DIR / "logo-76.webp", format="WEBP", quality=90, method=6)

    def make_square(size: int, bg=(9, 13, 18, 255)) -> Image.Image:
        canvas = Image.new("RGBA", (size, size), bg)
        pad = round(size * 0.1)
        inner = size - 2 * pad
        scale = min(inner / w, inner / h)
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.paste(resized, ((size - nw) // 2, (size - nh) // 2), resized)
        return canvas

    make_square(32, bg=(9, 13, 18, 0)).save(IMAGES_DIR / "favicon-32.png", format="PNG", optimize=True)
    make_square(180, bg=(9, 13, 18, 255)).save(IMAGES_DIR / "apple-touch-icon.png", format="PNG", optimize=True)


def build_og_svg() -> str:
    eyebrow = "EMBEDDED SECURITY · REAL-TIME SAFETY · SOFIA"
    l1 = "Safety-critical embedded architectures —"
    l2 = "built to be verified, not assumed."
    sub = "Embedded Linux · Product Security · Functional Safety"
    sans = "Inter, system-ui, -apple-system, Segoe UI, sans-serif"
    mono = "ui-monospace, Menlo, Consolas, monospace"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#FAFAF7"/>
  <rect x="96" y="112" width="6" height="296" fill="#0369A1"/>
  <text x="136" y="140" fill="#475569" font-family="{mono}" font-size="20" letter-spacing="2">{eyebrow}</text>
  <text x="136" y="240" fill="#0F172A" font-family="{sans}" font-size="47" font-weight="700">{l1}</text>
  <text x="136" y="310" fill="#0F172A" font-family="{sans}" font-size="47" font-weight="700">{l2}</text>
  <text x="136" y="390" fill="#334155" font-family="{sans}" font-size="26">{sub}</text>
  <line x1="96" y1="498" x2="1104" y2="498" stroke="#E5E7EB" stroke-width="2"/>
  <text x="96" y="548" fill="#475569" font-family="{mono}" font-size="20">nikidimitrow.com · Nikolay Dimitrow · Principal Systems Architect</text>
</svg>"""


def generate_og_images() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        # Embedded, because a page made with set_content() may not load file:// fonts
        font = base64.b64encode((ROOT / "assets/fonts/inter-400-latin.woff2").read_bytes()).decode()
        style = (f"<style>@font-face{{font-family:Inter;font-weight:400 700;"
                 f"src:url(data:font/woff2;base64,{font})}}</style>")
        svg_code = build_og_svg()
        (IMAGES_DIR / "og-en.svg").write_text(svg_code, encoding="utf-8")
        page.set_content(f"<!DOCTYPE html><html><head>{style}</head>"
                         f"<body style='margin:0;background:#FAFAF7'>{svg_code}</body></html>")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_timeout(200)
        page.screenshot(path=str(IMAGES_DIR / "og-en.png"))
        browser.close()


if __name__ == "__main__":
    if "--og-only" not in sys.argv:
        generate_icons()
    generate_og_images()
    print("Generated icons and OG image successfully.")
