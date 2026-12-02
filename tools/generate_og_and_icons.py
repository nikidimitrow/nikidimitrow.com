#!/usr/bin/env python3
"""Generate optimized logo variants, favicons, and 1200x630 OG images from SVG."""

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

    # Square padded helper for favicon-32 and apple-touch-icon (180x180)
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


OG_TEXT = {
    # page type -> lang -> (eyebrow, line1, line2, sub). "home" is written to og-<lang>.png,
    # the others to og-<type>-<lang>.png (picked up by tools/build.py via `og: <type>`).
    "home": {
        "en": ("SAFETY-CRITICAL SYSTEMS ARCHITECT · SOFIA", "Autonomous field systems that know",
               "where they are — and when to stop.", "Safety-critical edge AI for mines and the ground beneath them."),
        "bg": ("АРХИТЕКТ НА СИСТЕМИ, КРИТИЧНИ ЗА БЕЗОПАСНОСТТА", "Автономни полеви системи, които",
               "знаят къде са — и кога да спрат.", "Edge AI, критичен за безопасността, за мини и земята под тях."),
    },
    "work": {
        "en": ("WORK · CASE STUDIES", "Problem, constraints, approach,", "results — and the safety argument.",
               "Ground autonomy, edge AI and Geo AI."),
        "bg": ("ПРОЕКТИ · КАЗУСИ", "Проблем, ограничения, подход,", "резултати и аргумент за безопасност.",
               "Наземна автономност, edge AI и Geo AI."),
    },
    "build-log": {
        "en": ("BUILD LOG", "Building an autonomous dual-use", "mine cart, one entry a month.",
               "Goal · what was done · what broke · numbers · next step"),
        "bg": ("ДНЕВНИК", "Изграждане на автономна минна", "вагонетка, по един запис на месец.",
               "Цел · свършено · счупено · числа · следваща стъпка"),
    },
    "notes": {
        "en": ("NOTES", "Cheap information, edge AI", "and safety-critical AI.", "Long-form engineering notes, one idea each."),
        "bg": ("БЕЛЕЖКИ", "Евтина информация, edge AI", "и AI, критичен за безопасността.", "Подробни инженерни бележки, по една идея."),
    },
}


def build_og_svg(kind: str, lang: str) -> str:
    eyebrow, l1, l2, sub = OG_TEXT[kind][lang]
    sans = "Inter, system-ui, -apple-system, Segoe UI, sans-serif"
    mono = "ui-monospace, Menlo, Consolas, monospace"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#FAFAF7"/>
  <rect x="96" y="112" width="6" height="296" fill="#0369A1"/>
  <text x="136" y="140" fill="#475569" font-family="{mono}" font-size="20" letter-spacing="2">{eyebrow}</text>
  <text x="136" y="240" fill="#0F172A" font-family="{sans}" font-size="52" font-weight="700">{l1}</text>
  <text x="136" y="310" fill="#0F172A" font-family="{sans}" font-size="52" font-weight="700">{l2}</text>
  <text x="136" y="390" fill="#334155" font-family="{sans}" font-size="28">{sub}</text>
  <line x1="96" y1="498" x2="1104" y2="498" stroke="#E5E7EB" stroke-width="2"/>
  <text x="96" y="548" fill="#475569" font-family="{mono}" font-size="20">nikidimitrow.com · {"Николай Димитров" if lang == "bg" else "Nikolay Dimitrow"}</text>
</svg>"""


def generate_og_images() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        font = (ROOT / "assets/fonts/inter-400-latin.woff2").as_uri()
        font_cy = (ROOT / "assets/fonts/inter-400-cyrillic.woff2").as_uri()
        style = (f"<style>@font-face{{font-family:Inter;font-weight:400 700;src:url({font})}}"
                 f"@font-face{{font-family:Inter;font-weight:400 700;src:url({font_cy});unicode-range:U+0400-045F}}</style>")
        for kind in OG_TEXT:
            for lang in ("en", "bg"):
                name = f"og-{lang}" if kind == "home" else f"og-{kind}-{lang}"
                svg_code = build_og_svg(kind, lang)
                (IMAGES_DIR / f"{name}.svg").write_text(svg_code, encoding="utf-8")
                page.set_content(f"<!DOCTYPE html><html><head>{style}</head>"
                                 f"<body style='margin:0;background:#FAFAF7'>{svg_code}</body></html>")
                page.wait_for_timeout(200)
                page.screenshot(path=str(IMAGES_DIR / f"{name}.png"))
        browser.close()


if __name__ == "__main__":
    if "--og-only" not in sys.argv:
        generate_icons()
    generate_og_images()
    print("Generated icons and OG images successfully.")
