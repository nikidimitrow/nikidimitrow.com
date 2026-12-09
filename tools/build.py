#!/usr/bin/env python3
"""English-only static site generator for nikidimitrow.com — Python stdlib only.

    python tools/build.py            # build the public site into the repo root
    python tools/build.py --preview  # build everything INCLUDING drafts into _preview/
                                     # then: python -m http.server -d _preview 8000

Sources live in src/:
    src/site.json        config + UI strings
    src/_layout.html     shared page shell (head, header, footer)
    src/en/<path>.html   EN pages -> /<path>.html

Every source file starts with a front-matter block:
    ---
    title: Page title
    description: One sentence for meta/OG
    nav: projects             # which main-nav item is active
    draft: true               # excluded from public build and sitemap
    ---
    <section>...</section>

Generated files are recorded in .build-manifest so stale outputs are pruned automatically.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
LIST_KEYS = {"tags"}


@dataclass
class Page:
    src: Path
    lang: str
    rel: str
    meta: dict
    body: str

    @property
    def draft(self) -> bool:
        return bool(self.meta.get("draft"))

    @property
    def out_rel(self) -> str:
        return self.rel

    @property
    def url(self) -> str:
        u = "/" + self.out_rel
        if u.endswith("/index.html"):
            u = u[: -len("index.html")]
        return u


def parse_source(path: Path, lang: str, rel: str) -> Page:
    text = path.read_text(encoding="utf-8")
    meta: dict = {}
    body = text
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            if not line.strip() or line.strip().startswith("#"):
                continue
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if value.lower() in ("true", "false"):
                meta[key] = value.lower() == "true"
            elif key in LIST_KEYS:
                meta[key] = [v.strip() for v in value.split(",") if v.strip()]
            else:
                meta[key] = value
    return Page(path, lang, rel, meta, body.strip("\n"))


def load_pages(include_drafts: bool) -> list[Page]:
    pages = []
    base = SRC / "en"
    for path in sorted(base.rglob("*.html")):
        if path.name.startswith("_"):
            continue
        rel = path.relative_to(base).as_posix()
        page = parse_source(path, "en", rel)
        if page.draft and not include_drafts:
            continue
        pages.append(page)
    return pages


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def fill(template: str, values: dict) -> str:
    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"template variable '{key}' not provided")
        return str(values[key])
    return re.sub(r"\{\{\s*([\w_]+)\s*\}\}", sub, template)


def obf_email(cfg: dict, label: str) -> str:
    addr = f"{cfg['email_user']}@{cfg['email_domain']}"
    ent = "".join(f"&#{ord(c)};" for c in addr)
    return (f'<span class="obf-email" data-u="{cfg["email_user"]}" data-d="{cfg["email_domain"]}" '
            f'data-label="{esc(label)}"><noscript>{ent}</noscript></span>')


class Site:
    def __init__(self, preview: bool):
        self.preview = preview
        self.out = ROOT / "_preview" if preview else ROOT
        self.cfg = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
        self.layout = (SRC / "_layout.html").read_text(encoding="utf-8")
        self.pages = load_pages(include_drafts=preview)
        self.by_rel = {p.rel: p for p in self.pages}
        self.written: list[str] = []

    def t(self) -> dict:
        return self.cfg["i18n"]["en"]

    def nav_html(self, page: Page) -> str:
        t = self.t()
        items = []
        for key, href, label in t["nav"]:
            cur = ' aria-current="page"' if page.meta.get("nav") == key else ""
            items.append(f'<li><a href="{href}"{cur}>{esc(label)}</a></li>')
        return "\n".join("            " + i for i in items)

    def footer_html(self) -> str:
        t = self.t()
        cfg = self.cfg
        links = [
            f'<li><a href="{cfg["github"]}" target="_blank" rel="noopener">GitHub</a></li>',
            f'<li>{obf_email(cfg, t["email_label"])}</li>',
            f'<!-- TODO(Niki): add {cfg["cv_url"]} to the repo -->',
            f'<li><a href="{cfg["cv_url"]}">{esc(t["cv_footer"])}</a></li>',
        ]
        ul = '<ul class="footer-nav-list">\n' + "\n".join("          " + i for i in links) + "\n        </ul>"
        return fill("""<div class="container footer-grid footer-compact">
      <div class="footer-col">
        <div class="footer-meta">
          <strong>{{name}}</strong> · {{tagline}}
          <p class="footer-copyright">© {{year}} {{name}}</p>
        </div>
      </div>
      <div class="footer-col">
        <h2 class="footer-heading">{{links_h}}</h2>
        {{links}}
      </div>
    </div>""", {
            "name": esc(t["site_name"]),
            "tagline": esc(t["footer_tagline"]),
            "year": date.today().year,
            "links_h": esc(t["footer_links_heading"]),
            "links": ul,
        })

    def head_meta(self, page: Page) -> dict:
        t = self.t()
        base = self.cfg["base_url"]
        title = page.meta.get("title", "")
        full_title = title if page.meta.get("title_full") else f"{title} — {t['site_name']}"
        if page.draft:
            full_title = "DRAFT: " + full_title
        desc = page.meta.get("description") or t["default_description"]
        canonical = base + page.url
        robots = '  <meta name="robots" content="noindex">\n' if (page.meta.get("noindex") or page.draft) else ""
        return {
            "lang": "en",
            "full_title": esc(full_title),
            "description": esc(desc),
            "og_title": esc(title),
            "robots": robots,
            "canonical": canonical,
            "og_locale": t["og_locale"],
            "og_type": "website",
            "og_image": f"{base}/assets/images/og-en.png",
            "head_extra": "",
        }

    def directives(self, page: Page, text: str) -> str:
        def sub(m):
            name, arg = m.group(1), (m.group(2) or "")
            fn = DIRECTIVES.get(name)
            if not fn:
                raise KeyError(f"{page.src}: unknown directive {{{{{name}}}}}")
            return fn(self, page, arg)
        return re.sub(r"\{\{\s*([a-z][\w-]*)(?::([^}]*))?\s*\}\}", sub, text)

    def render(self, page: Page) -> str:
        t = self.t()
        values = self.head_meta(page)
        content = self.directives(page, page.body)
        if page.draft:
            content = f'<div class="draft-banner" role="note">{esc(t["draft_banner"])}</div>\n' + content
        values.update({
            "skip": esc(t["skip"]),
            "home": "/",
            "logo_alt": esc(t["logo_alt"]),
            "brand_first": esc(t["brand_first"]),
            "brand_last": esc(t["brand_last"]),
            "brand_subtitle": esc(t["brand_subtitle"]),
            "menu": esc(t["menu"]),
            "menu_label": esc(t["menu_label"]),
            "nav_label": esc(t["nav_label"]),
            "nav": self.nav_html(page),
            "cv_url": self.cfg["cv_url"],
            "cv_cta": esc(t["cv_cta"]),
            "theme_aria": esc(t["theme_auto_aria"]),
            "theme_short": esc(t["theme_auto_short"]),
            "content": content,
            "footer": self.footer_html(),
        })
        return fill(self.layout, values)

    def write(self, rel: str, text: str) -> None:
        path = self.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        self.written.append(rel)

    def build(self) -> None:
        if self.preview:
            if self.out.exists():
                shutil.rmtree(self.out)
            shutil.copytree(ROOT / "assets", self.out / "assets")
        for page in self.pages:
            self.write(page.out_rel, self.render(page))
        self.build_redirects()
        if not self.preview:
            self.build_sitemap()
            self.prune()
        print(f"built {len(self.written)} files into {self.out}")

    def build_redirects(self) -> None:
        base = self.cfg["base_url"]
        for r in self.cfg.get("redirects", []):
            src = r["from"].lstrip("/")
            to = r["to"]
            self.write(src, f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Moved</title>
  <meta name="robots" content="noindex">
  <link rel="canonical" href="{base}{to}">
  <meta http-equiv="refresh" content="0; url={to}">
</head>
<body>
  <p>This page has moved to <a href="{to}">{base}{to}</a>.</p>
</body>
</html>
""")

    def build_sitemap(self) -> None:
        base = self.cfg["base_url"]
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]
        for p in self.pages:
            if p.draft or p.meta.get("noindex") or p.rel == "404.html":
                continue
            lines.append("  <url>")
            lines.append(f"    <loc>{base}{p.url}</loc>")
            lines.append("  </url>")
        lines.append("</urlset>")
        self.write("sitemap.xml", "\n".join(lines) + "\n")

    def prune(self) -> None:
        manifest = ROOT / ".build-manifest"
        old = set(manifest.read_text(encoding="utf-8").split()) if manifest.exists() else set()
        new = set(self.written)
        for rel in sorted(old - new):
            path = ROOT / rel
            if path.exists():
                path.unlink()
                print("removed stale", rel)
        manifest.write_text("\n".join(sorted(new)) + "\n", encoding="utf-8", newline="\n")


def d_email(site: Site, page: Page, arg: str) -> str:
    return obf_email(site.cfg, arg or site.t()["email_label"])


def d_include(site: Site, page: Page, arg: str) -> str:
    other = site.by_rel.get(arg.strip())
    if not other:
        raise KeyError(f"{page.src}: include target {arg} not found")
    m = re.search(r"<!-- include:start -->(.*?)<!-- include:end -->", other.body, re.S)
    return m.group(1).strip() if m else ""


DIRECTIVES = {
    "email": d_email,
    "include": d_include,
}


if __name__ == "__main__":
    Site(preview="--preview" in sys.argv).build()
