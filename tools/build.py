#!/usr/bin/env python3
"""Static site generator for nikidimitrow.com — Python stdlib only.

    python tools/build.py            # build the public site into the repo root
    python tools/build.py --preview  # build everything INCLUDING drafts into _preview/
                                     # then: python -m http.server -d _preview 8000

Sources live in src/:
    src/site.json        config + UI strings (newsletter_form_url lives here)
    src/_layout.html     the one page shell (head, header, footer)
    src/en/<path>.html   EN pages  -> /<path>.html
    src/bg/<path>.html   BG pages  -> /bg/<path>.html

Every source file starts with a front-matter block:
    ---
    title: Page title
    description: One sentence for meta/OG
    nav: work                 # which main-nav item is active
    draft: true               # never built into the public site, listings or feeds
    ---
    <section>...</section>

Collections (by folder): work/*.html (case studies), build-log/*.html (entries),
notes/*.html (notes). Their bodies are split into named sections with lines like
`## problem`; see the README block in each template file under src/en/.

Page bodies may contain directives such as {{list:notes-latest:3}} — see DIRECTIVES.
Generated files are recorded in .build-manifest so stale outputs are removed.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
LIST_KEYS = {"domains", "subsystems", "tags", "related"}
COLLECTIONS = ("work", "build-log", "notes")


# --------------------------------------------------------------------------- model
@dataclass
class Page:
    src: Path
    lang: str
    rel: str                     # path relative to the language root, e.g. "work/index.html"
    meta: dict
    body: str
    sections: dict = field(default_factory=dict)

    @property
    def draft(self) -> bool:
        return bool(self.meta.get("draft"))

    @property
    def collection(self) -> str | None:
        parts = self.rel.split("/")
        if len(parts) == 2 and parts[0] in COLLECTIONS and parts[1] != "index.html":
            return parts[0]
        return None

    @property
    def out_rel(self) -> str:
        prefix = "" if self.lang == "en" else "bg/"
        return prefix + self.rel

    @property
    def url(self) -> str:
        u = "/" + self.out_rel
        if u.endswith("/index.html"):
            u = u[: -len("index.html")]
        return u

    @property
    def date(self) -> date | None:
        d = self.meta.get("date")
        if not d or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(d)):
            return None
        return date.fromisoformat(str(d))


# --------------------------------------------------------------------------- parsing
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
    page = Page(path, lang, rel, meta, body.strip("\n"))
    if page.collection or meta.get("layout") in ("case", "log", "note"):
        page.sections = split_sections(page.body)
    return page


def split_sections(body: str) -> dict:
    """Split a body on lines of the form `## name` into {name: html}."""
    sections: dict = {}
    current = "_intro"
    buf: list[str] = []
    for line in body.splitlines():
        m = re.match(r"^##\s+([\w-]+)\s*$", line)
        if m:
            sections[current] = "\n".join(buf).strip()
            current, buf = m.group(1), []
        else:
            buf.append(line)
    sections[current] = "\n".join(buf).strip()
    return {k: v for k, v in sections.items() if v}


def load_pages(include_drafts: bool) -> list[Page]:
    pages = []
    for lang in ("en", "bg"):
        base = SRC / lang
        for path in sorted(base.rglob("*.html")):
            rel = path.relative_to(base).as_posix()
            if path.name.startswith("_"):      # _template.html etc. are documentation, never built
                continue
            page = parse_source(path, lang, rel)
            if page.draft and not include_drafts:
                continue
            pages.append(page)
    return pages


# --------------------------------------------------------------------------- helpers
def esc(s) -> str:
    return html.escape(str(s), quote=True)


def fill(template: str, values: dict) -> str:
    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"template variable '{key}' not provided")
        return str(values[key])
    return re.sub(r"\{\{\s*([\w_]+)\s*\}\}", sub, template)


def lang_url(url: str, lang: str) -> str:
    """Map an EN site path to its equivalent in `lang`."""
    if lang == "en" or url.startswith(("http", "mailto:", "#")):
        return url
    return "/bg" + url


def fmt_date(d: date | None, lang: str, t: dict) -> str:
    if not d:
        return ""
    month = t["months"][d.month - 1]
    return f"{d.day} {month} {d.year}"


def obf_email(cfg: dict, label: str) -> str:
    addr = f"{cfg['email_user']}@{cfg['email_domain']}"
    ent = "".join(f"&#{ord(c)};" for c in addr)
    return (f'<span class="obf-email" data-u="{cfg["email_user"]}" data-d="{cfg["email_domain"]}" '
            f'data-label="{esc(label)}"><noscript>{ent}</noscript></span>')


# --------------------------------------------------------------------------- site
class Site:
    def __init__(self, preview: bool):
        self.preview = preview
        self.out = ROOT / "_preview" if preview else ROOT
        self.cfg = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
        self.layout = (SRC / "_layout.html").read_text(encoding="utf-8")
        self.pages = load_pages(include_drafts=preview)
        self.by_key = {(p.lang, p.rel): p for p in self.pages}
        self.written: list[str] = []

    # ---- collections
    def collection(self, name: str, lang: str) -> list[Page]:
        items = [p for p in self.pages if p.collection == name and p.lang == lang]
        if name == "notes" and lang != "en":
            # D5: notes without a translation are listed in EN, marked "(in English)"
            have = {p.rel for p in items}
            items += [p for p in self.pages if p.collection == "notes" and p.lang == "en" and p.rel not in have]
        if name == "work":
            return sorted(items, key=lambda p: int(p.meta.get("order", 99)))
        if name == "build-log":
            return sorted(items, key=lambda p: int(p.meta.get("number", 0)), reverse=True)
        return sorted(items, key=lambda p: (p.date or date.min, p.rel), reverse=True)

    def counterpart(self, page: Page) -> Page | None:
        other = "bg" if page.lang == "en" else "en"
        return self.by_key.get((other, page.rel))

    def other_lang_url(self, page: Page) -> str:
        """URL of this page in the other language, or of the nearest section index."""
        other = "bg" if page.lang == "en" else "en"
        cp = self.counterpart(page)
        if cp and (self.preview or not cp.draft):
            return cp.url
        section = page.rel.split("/")[0] if "/" in page.rel else ""
        base = {"work": "/work/", "build-log": "/build-log/", "notes": "/notes.html"}.get(section, "/")
        return lang_url(base, other)

    def t(self, lang: str) -> dict:
        return self.cfg["i18n"][lang]

    # ---- shared chrome
    def nav_html(self, page: Page) -> str:
        t = self.t(page.lang)
        items = []
        for key, href, label in t["nav"]:
            cur = ' aria-current="page"' if page.meta.get("nav") == key else ""
            cls = ' class="nav-cta"' if key == "contact" else ""
            items.append(f'<li><a href="{lang_url(href, page.lang)}"{cls}{cur}>{esc(label)}</a></li>')
        return "\n".join("            " + i for i in items)

    def lang_switch(self, page: Page) -> str:
        other_url = self.other_lang_url(page)
        en_url = page.url if page.lang == "en" else other_url
        bg_url = page.url if page.lang == "bg" else other_url
        t = self.t(page.lang)
        en_attr = ' class="active" aria-current="true"' if page.lang == "en" else ' lang="en"'
        bg_attr = ' class="active" aria-current="true"' if page.lang == "bg" else ' lang="bg"'
        return (f'<div class="lang-switch" aria-label="{esc(t["lang_label"])}">\n'
                f'          <a href="{en_url}"{en_attr}>EN</a>\n'
                f'          <a href="{bg_url}"{bg_attr}>BG</a>\n'
                f'        </div>')

    def footer_html(self, page: Page) -> str:
        t = self.t(page.lang)
        cfg = self.cfg
        site_links = [f'<li><a href="{lang_url(h, page.lang)}">{esc(l)}</a></li>' for h, l in t["footer_site"]]
        feed_links = [f'<li><a href="{h}">{esc(l)}</a></li>' for h, l in t["footer_feeds"]]
        if cfg.get("newsletter_form_url"):
            feed_links.append(f'<li><a href="{lang_url("/", page.lang)}#subscribe">{esc(t["newsletter"])}</a></li>')
        profiles = [f'<li><a href="{cfg["github"]}" rel="noopener">GitHub</a></li>',
                    "<!-- TODO(Niki): add LinkedIn, Hugging Face, ORCID links when available -->",
                    f"<li>{obf_email(cfg, t['email_label'])}</li>"]
        other = "bg" if page.lang == "en" else "en"
        other_url = self.other_lang_url(page)
        profiles.append(f'<li><a href="{other_url}" lang="{other}">{esc(t["other_lang_name"])}</a></li>')

        def ul(items):
            return '<ul class="footer-nav-list">\n' + "\n".join("          " + i for i in items) + "\n        </ul>"

        return fill("""<div class="container footer-grid">
      <div class="footer-col">
        <div class="footer-meta">
          <strong>{{name}}</strong> · {{tagline}}<br>
          <p class="footer-copyright">© {{year}} {{name}}</p>
        </div>
      </div>
      <div class="footer-col">
        <h2 class="footer-heading">{{site_h}}</h2>
        {{site}}
      </div>
      <div class="footer-col">
        <h2 class="footer-heading">{{feeds_h}}</h2>
        {{feeds}}
      </div>
      <div class="footer-col">
        <h2 class="footer-heading">{{profiles_h}}</h2>
        {{profiles}}
      </div>
    </div>""", {
            "name": esc(t["site_name"]), "tagline": esc(t["footer_tagline"]),
            "year": date.today().year, "site_h": esc(t["footer_site_heading"]), "site": ul(site_links),
            "feeds_h": esc(t["footer_feeds_heading"]), "feeds": ul(feed_links),
            "profiles_h": esc(t["footer_profiles_heading"]), "profiles": ul(profiles),
        })

    def head_meta(self, page: Page) -> dict:
        t = self.t(page.lang)
        base = self.cfg["base_url"]
        title = page.meta.get("title", "")
        full_title = title if page.meta.get("title_full") else f"{title} — {t['site_name']}"
        if page.draft:
            full_title = "DRAFT: " + full_title
        desc = page.meta.get("description") or page.meta.get("summary") or t["default_description"]
        canonical = base + page.url
        cp = self.counterpart(page)
        alt_lines = []
        if cp and not cp.draft and not page.meta.get("noindex"):
            en = page if page.lang == "en" else cp
            bg = page if page.lang == "bg" else cp
            alt_lines = [
                f'<link rel="alternate" hreflang="en" href="{base}{en.url}">',
                f'<link rel="alternate" hreflang="bg" href="{base}{bg.url}">',
                f'<link rel="alternate" hreflang="x-default" href="{base}{en.url}">',
            ]
        feeds = [(t["feed_all_title"], "/feed.xml")]
        section_feed = page.meta.get("feed")
        if section_feed in ("notes", "all"):
            feeds.append((t["feed_notes_title"], "/notes/feed.xml"))
        if section_feed in ("build-log", "all"):
            feeds.append((t["feed_log_title"], "/build-log/feed.xml"))
        for title_f, href in feeds:
            alt_lines.append(f'<link rel="alternate" type="application/atom+xml" title="{esc(title_f)}" href="{href}">')
        og_type = page.meta.get("og", "") or (page.collection or "")
        og_img = f"og-{og_type}-{page.lang}.png" if og_type else f"og-{page.lang}.png"
        if not (ROOT / "assets/images" / og_img).exists():
            og_img = f"og-{page.lang}.png"
        robots = '  <meta name="robots" content="noindex">\n' if (page.meta.get("noindex") or page.draft) else ""
        head_extra = ""
        if page.meta.get("math") and not (ROOT / "assets/vendor/katex").exists():
            print(f"WARNING: {page.src} sets math: true but assets/vendor/katex/ is missing (see notes/_template.html)")
        if page.meta.get("math"):
            head_extra = '  <link rel="stylesheet" href="/assets/vendor/katex/katex.min.css">\n' \
                         '  <script defer src="/assets/vendor/katex/katex.min.js"></script>\n' \
                         '  <script defer src="/assets/vendor/katex/auto-render.min.js" onload="renderMathInElement(document.body)"></script>\n'
        return {
            "lang": page.lang,
            "full_title": esc(full_title),
            "description": esc(desc),
            "og_title": esc(title),
            "robots": robots,
            "canonical": canonical,
            "alternates": "\n".join("  " + l for l in alt_lines),
            "og_locale": t["og_locale"],
            "og_locale_alt": self.t("bg" if page.lang == "en" else "en")["og_locale"],
            "og_type": "article" if page.collection in ("notes", "build-log") else "website",
            "og_image": f"{base}/assets/images/{og_img}",
            "head_extra": head_extra,
        }

    # ---- directives inside bodies
    def directives(self, page: Page, text: str) -> str:
        def sub(m):
            name, arg = m.group(1), (m.group(2) or "")
            fn = DIRECTIVES.get(name)
            if not fn:
                raise KeyError(f"{page.src}: unknown directive {{{{{name}}}}}")
            return fn(self, page, arg)
        return re.sub(r"\{\{\s*([a-z][\w-]*)(?::([^}]*))?\s*\}\}", sub, text)

    # ---- rendering
    def render_body(self, page: Page) -> str:
        layout = page.meta.get("layout")
        if layout == "case" or page.collection == "work":
            body = render_case(self, page)
        elif layout == "log" or page.collection == "build-log":
            body = render_log(self, page)
        elif layout == "note" or page.collection == "notes":
            body = render_note(self, page)
        else:
            body = page.body
        return self.directives(page, body)

    def render(self, page: Page) -> str:
        t = self.t(page.lang)
        values = self.head_meta(page)
        content = self.render_body(page)
        if page.draft:
            content = f'<div class="draft-banner" role="note">{esc(t["draft_banner"])}</div>\n' + content
        values.update({
            "skip": esc(t["skip"]),
            "home": lang_url("/", page.lang),
            "logo_alt": esc(t["logo_alt"]),
            "brand_first": esc(t["brand_first"]),
            "brand_last": esc(t["brand_last"]),
            "menu": esc(t["menu"]),
            "menu_label": esc(t["menu_label"]),
            "nav_label": esc(t["nav_label"]),
            "nav": self.nav_html(page),
            "theme_aria": esc(t["theme_auto_aria"]),
            "theme_short": esc(t["theme_auto_short"]),
            "lang_switch": self.lang_switch(page),
            "content": content,
            "footer": self.footer_html(page),
        })
        return fill(self.layout, values)

    # ---- output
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
        self.build_feeds()
        if not self.preview:
            self.build_sitemap()
            self.prune()
        print(f"built {len(self.written)} files into {self.out}")
        drafts = [p for p in self.pages if p.draft]
        if drafts:
            print("drafts included (preview only):", ", ".join(p.out_rel for p in drafts))

    def build_redirects(self) -> None:
        for r in self.cfg.get("redirects", []):
            for lang in ("en", "bg"):
                if lang == "bg" and not r.get("bg", True):
                    continue
                src = r["from"].lstrip("/")
                rel = src if lang == "en" else "bg/" + src
                to = lang_url(r["to"], lang)
                hash_map = {k: lang_url(v, lang) for k, v in r.get("hash_map", {}).items()}
                self.write(rel, redirect_html(self.cfg["base_url"], to, lang, hash_map, self.t(lang)))

    def build_feeds(self) -> None:
        notes = self.collection("notes", "en")
        log = self.collection("build-log", "en")
        all_items = sorted(notes + log, key=lambda p: (p.date or date.min), reverse=True)
        t = self.t("en")
        self.write("feed.xml", atom(self, t["feed_all_title"], "/feed.xml", "/", all_items))
        self.write("notes/feed.xml", atom(self, t["feed_notes_title"], "/notes/feed.xml", "/notes.html", notes))
        self.write("build-log/feed.xml", atom(self, t["feed_log_title"], "/build-log/feed.xml", "/build-log/", log))

    def build_sitemap(self) -> None:
        base = self.cfg["base_url"]
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                 'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
        for p in self.pages:
            if p.draft or p.meta.get("noindex") or p.rel == "404.html":
                continue
            lines.append("  <url>")
            lines.append(f"    <loc>{base}{p.url}</loc>")
            cp = self.counterpart(p)
            if cp and not cp.draft:
                for q in sorted((p, cp), key=lambda x: x.lang != "en"):
                    lines.append(f'    <xhtml:link rel="alternate" hreflang="{q.lang}" href="{base}{q.url}"/>')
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


# --------------------------------------------------------------------------- redirects & feeds
def redirect_html(base: str, to: str, lang: str, hash_map: dict, t: dict) -> str:
    script = ""
    if hash_map:
        script = ("<script>(function(){var m=" + json.dumps(hash_map, ensure_ascii=False) +
                  ";var h=location.hash.slice(1);if(m[h])location.replace(m[h]);})();</script>\n  ")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="UTF-8">
  <title>{esc(t['moved_title'])}</title>
  <meta name="robots" content="noindex">
  <link rel="canonical" href="{base}{to}">
  {script}<meta http-equiv="refresh" content="0; url={to}">
</head>
<body>
  <p>{esc(t['moved_text'])} <a href="{to}">{base}{to}</a></p>
</body>
</html>
"""


def atom(site: Site, title: str, self_path: str, alt_path: str, items: list[Page]) -> str:
    base = site.cfg["base_url"]
    updated = max((p.date for p in items if p.date), default=None)
    updated_s = (datetime.combine(updated, datetime.min.time(), timezone.utc) if updated
                 else datetime(2026, 11, 13, tzinfo=timezone.utc)).isoformat()
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom">',
           f"  <title>{esc(title)}</title>",
           f'  <link href="{base}{self_path}" rel="self"/>',
           f'  <link href="{base}{alt_path}"/>',
           f"  <id>{base}{self_path}</id>",
           f"  <updated>{updated_s}</updated>",
           f"  <author><name>{esc(site.cfg['author'])}</name></author>"]
    for p in items:
        d = p.date or date(2026, 1, 1)
        stamp = datetime.combine(d, datetime.min.time(), timezone.utc).isoformat()
        content = site.render_body(p)
        out += ["  <entry>",
                f"    <title>{esc(entry_title(site, p))}</title>",
                f'    <link href="{base}{p.url}"/>',
                f"    <id>{base}{p.url}</id>",
                f"    <updated>{stamp}</updated>",
                f"    <summary>{esc(p.meta.get('description', ''))}</summary>",
                f'    <content type="html">{esc(content)}</content>',
                "  </entry>"]
    out.append("</feed>")
    return "\n".join(out) + "\n"


def entry_title(site: Site, p: Page) -> str:
    if p.collection == "build-log":
        return f"{site.t(p.lang)['log_name']} #{p.meta.get('number', '?')} — {p.meta.get('title', '')}"
    return p.meta.get("title", "")


# --------------------------------------------------------------------------- templates
STATUS = ("planned", "in-progress", "done")


def status_badge(t: dict, status: str) -> str:
    status = status if status in STATUS else "planned"
    return f'<span class="status-badge status-{status}">{esc(t["status"][status])}</span>'


def domain_chips(t: dict, domains: list) -> str:
    return "".join(f'<span class="tag">{esc(t["domains"].get(d, d))}</span>' for d in domains)


def todo_block(t: dict, what: str) -> str:
    return f'<p class="todo">{esc(t["todo_text"])}</p>\n<!-- TODO(Niki): {what} -->'


def render_case(site: Site, page: Page) -> str:
    t = site.t(page.lang)
    m, s = page.meta, page.sections
    blocks = []
    for key in ("problem", "constraints", "approach", "results", "safety", "artifacts", "related"):
        if key == "safety" and m.get("safety") == "none":
            continue
        content = s.get(key) or todo_block(t, f"{key} for {m.get('title')}")
        cls = "case-section case-safety" if key == "safety" else "case-section"
        blocks.append(f'<section class="{cls}" aria-labelledby="h-{key}">\n'
                      f'  <h2 id="h-{key}">{esc(t["case_headings"][key])}</h2>\n{content}\n</section>')
    code = f'<span class="case-code">{esc(m["code"])}</span>' if m.get("code") else ""
    intro = s.get("_intro", "")
    return f"""<article class="section case-page">
  <div class="container prose-wide">
    <p class="breadcrumb"><a href="{lang_url('/work/', page.lang)}">{esc(t['work_name'])}</a> /</p>
    <header class="case-header">
      <div class="tag-list">{code}{status_badge(t, m.get('status', 'planned'))}{domain_chips(t, m.get('domains', []))}</div>
      <h1>{esc(m.get('title', ''))}</h1>
      <p class="lead">{esc(m.get('summary', m.get('description', '')))}</p>
    </header>
    {intro}
    {chr(10).join(blocks)}
  </div>
</article>"""


def render_log(site: Site, page: Page) -> str:
    t = site.t(page.lang)
    m, s = page.meta, page.sections
    blocks = []
    for key in ("goal", "done", "broke", "numbers", "next", "media"):
        if key == "media" and "media" not in s:
            continue
        content = s.get(key) or todo_block(t, f"{key} for Build Log #{m.get('number')}")
        blocks.append(f'<section class="log-section" aria-labelledby="h-{key}">\n'
                      f'  <h2 id="h-{key}">{esc(t["log_headings"][key])}</h2>\n{content}\n</section>')
    subs = "".join(f'<span class="tag tag-sub">{esc(t["subsystems"].get(x, x))}</span>' for x in m.get("subsystems", []))
    when = fmt_date(page.date, page.lang, t) or t["undated"]
    return f"""<article class="section post">
  <div class="container prose">
    <p class="breadcrumb"><a href="{lang_url('/build-log/', page.lang)}">{esc(t['log_name'])}</a> /</p>
    <header class="post-header">
      <p class="post-kicker">{esc(t['log_name'])} #{esc(m.get('number', '?'))} · {esc(t['phases'].get(m.get('phase', ''), m.get('phase', '')))}</p>
      <h1>{esc(m.get('title', ''))}</h1>
      <p class="post-meta"><time{f' datetime="{page.date}"' if page.date else ''}>{esc(when)}</time></p>
      <div class="tag-list">{subs}</div>
    </header>
    {s.get('_intro', '')}
    {chr(10).join(blocks)}
  </div>
</article>"""


def render_note(site: Site, page: Page) -> str:
    t = site.t(page.lang)
    m = page.meta
    series = t["series"].get(m.get("series", ""), m.get("series", ""))
    issue = f" · {t['issue']} {esc(m['issue'])}" if m.get("issue") else ""
    when = fmt_date(page.date, page.lang, t) or t["undated"]
    lang_note = ""
    if m.get("content_lang") and m["content_lang"] != page.lang:
        lang_note = f'<p class="post-meta">{esc(t["in_english"])}</p>'
    return f"""<article class="section post">
  <div class="container prose">
    <p class="breadcrumb"><a href="{lang_url('/notes.html', page.lang)}">{esc(t['notes_name'])}</a> /</p>
    <header class="post-header">
      <p class="post-kicker">{esc(series)}{issue}</p>
      <h1>{esc(m.get('title', ''))}</h1>
      <p class="post-meta"><time{f' datetime="{page.date}"' if page.date else ''}>{esc(when)}</time></p>
      {lang_note}
    </header>
    <div class="post-body">
{page.body}
    </div>
  </div>
</article>"""


# --------------------------------------------------------------------------- directives
def d_work_list(site: Site, page: Page, arg: str) -> str:
    t = site.t(page.lang)
    items = site.collection("work", page.lang)
    if arg == "featured":
        items = [p for p in items if p.meta.get("featured")][:3]
        cards = []
        for p in items:
            cards.append(f"""<article class="card">
  <div class="tag-list">{status_badge(t, p.meta.get('status', 'planned'))}{domain_chips(t, p.meta.get('domains', []))}</div>
  <h3><a href="{p.url}" class="stretched-link">{esc(p.meta.get('title', ''))}</a></h3>
  <p>{esc(p.meta.get('summary', ''))}</p>
</article>""")
        return '<div class="grid-3">\n' + "\n".join(cards) + "\n</div>"
    rows = []
    for p in items:
        doms = " ".join(p.meta.get("domains", []))
        rows.append(f"""<li class="work-row" data-tags="{esc(doms)}">
  <span class="work-code">{esc(p.meta.get('code', ''))}</span>
  <span class="work-main"><a href="{p.url}">{esc(p.meta.get('title', ''))}</a>
    <span class="work-summary">{esc(p.meta.get('summary', ''))}</span></span>
  <span class="work-meta">{domain_chips(t, p.meta.get('domains', []))}{status_badge(t, p.meta.get('status', 'planned'))}</span>
</li>""")
    return '<ul class="work-list" role="list">\n' + "\n".join(rows) + "\n</ul>"


def d_work_count(site: Site, page: Page, arg: str) -> str:
    return str(len(site.collection("work", page.lang)))


def log_row(site: Site, page: Page, p: Page) -> str:
    t = site.t(page.lang)
    subs = "".join(f'<span class="tag tag-sub">{esc(t["subsystems"].get(x, x))}</span>' for x in p.meta.get("subsystems", []))
    draft = f' <span class="status-badge status-planned">{esc(t["draft"])}</span>' if p.draft else ""
    when = fmt_date(p.date, page.lang, t) or t["undated"]
    return f"""<li class="entry-row">
  <span class="entry-num">#{esc(p.meta.get('number', '?'))}</span>
  <span class="entry-main"><a href="{p.url}">{esc(p.meta.get('title', ''))}</a>{draft}
    <span class="entry-meta"><time{f' datetime="{p.date}"' if p.date else ''}>{esc(when)}</time></span></span>
  <span class="entry-tags">{subs}</span>
</li>"""


def d_log_latest(site: Site, page: Page, arg: str) -> str:
    t = site.t(page.lang)
    items = site.collection("build-log", page.lang)[: int(arg or 3)]
    if not items:
        return f'<p class="empty-note">{t["log_empty"]}</p>'
    return '<ul class="entry-list" role="list">\n' + "\n".join(log_row(site, page, p) for p in items) + "\n</ul>"


def d_log_index(site: Site, page: Page, arg: str) -> str:
    t = site.t(page.lang)
    items = site.collection("build-log", page.lang)
    if not items:
        return f'<p class="empty-note">{t["log_empty"]}</p>'
    out, phases = [], []
    for p in items:
        ph = p.meta.get("phase", "")
        if ph not in phases:
            phases.append(ph)
    for ph in phases:
        group = [p for p in items if p.meta.get("phase", "") == ph]
        out.append(f'<section class="phase-group"><h2>{esc(t["phases"].get(ph, ph))}</h2>\n'
                   '<ul class="entry-list" role="list">\n' + "\n".join(log_row(site, page, p) for p in group) +
                   "\n</ul></section>")
    return "\n".join(out)


def note_row(site: Site, page: Page, p: Page) -> str:
    t = site.t(page.lang)
    series = t["series"].get(p.meta.get("series", ""), p.meta.get("series", ""))
    issue = f" · {t['issue']} {esc(p.meta['issue'])}" if p.meta.get("issue") else ""
    draft = f' <span class="status-badge status-planned">{esc(t["draft"])}</span>' if p.draft else ""
    lang_marker = ""
    if p.lang != page.lang:
        lang_marker = f' <span class="lang-marker">({esc(t["in_english_short"])})</span>'
    when = fmt_date(p.date, page.lang, t) or t["undated"]
    return f"""<li class="entry-row" data-tags="{esc(p.meta.get('series', ''))}">
  <span class="entry-main"><a href="{p.url}"{f' lang="{p.lang}"' if p.lang != page.lang else ''}>{esc(p.meta.get('title', ''))}</a>{lang_marker}{draft}
    <span class="entry-meta"><time{f' datetime="{p.date}"' if p.date else ''}>{esc(when)}</time></span></span>
  <span class="entry-tags"><span class="tag">{esc(series)}{issue}</span></span>
</li>"""


def d_notes_list(site: Site, page: Page, arg: str) -> str:
    """{{notes}} all notes, {{notes:3}} latest three, {{notes:index}} all + series filter chips."""
    t = site.t(page.lang)
    items = site.collection("notes", page.lang)
    chips = ""
    if arg == "index":
        present = [s for s in t["series"] if any(p.meta.get("series") == s for p in items)]
        if len(present) > 1:
            btns = [f'<button type="button" class="chip" data-filter="all" aria-pressed="true">{esc(t["all"])}</button>']
            btns += [f'<button type="button" class="chip" data-filter="{s}" aria-pressed="false">{esc(t["series"][s])}</button>' for s in present]
            chips = f'<div class="filter-bar" role="group" aria-label="{esc(t["filter_series"])}">' + "".join(btns) + "</div>\n"
    elif arg:
        items = items[: int(arg)]
    if not items:
        return f'<p class="empty-note">{t["notes_empty"]}</p>'
    return chips + '<ul class="entry-list" role="list">\n' + "\n".join(note_row(site, page, p) for p in items) + "\n</ul>"


def d_notes_section(site: Site, page: Page, arg: str) -> str:
    """Home-page notes block: rendered only when at least one note is published."""
    t = site.t(page.lang)
    items = site.collection("notes", page.lang)[: int(arg or 3)]
    if not items:
        return ""
    return f"""<section class="section" aria-labelledby="latest-notes">
  <div class="container">
    <div class="section-header row-header">
      <h2 id="latest-notes">{esc(t['latest_notes'])}</h2>
      <a href="{lang_url('/notes.html', page.lang)}" class="btn-link">{esc(t['all_notes'])} →</a>
    </div>
    <ul class="entry-list" role="list">
{chr(10).join(note_row(site, page, p) for p in items)}
    </ul>
  </div>
</section>"""


def d_subscribe(site: Site, page: Page, arg: str) -> str:
    t = site.t(page.lang)
    url = site.cfg.get("newsletter_form_url", "")
    feeds = (f'<ul class="feed-links" role="list">'
             f'<li><a href="/feed.xml">{esc(t["feed_all_short"])}</a></li>'
             f'<li><a href="/notes/feed.xml">{esc(t["feed_notes_short"])}</a></li>'
             f'<li><a href="/build-log/feed.xml">{esc(t["feed_log_short"])}</a></li></ul>')
    if url:
        form = f"""<form class="subscribe-form" action="{esc(url)}" method="post">
  <label for="sub-email">{esc(t['newsletter_label'])}</label>
  <div class="subscribe-row">
    <input id="sub-email" type="email" name="{esc(site.cfg.get('newsletter_email_field', 'email'))}" autocomplete="email" required>
    <button type="submit" class="btn btn-primary">{esc(t['newsletter_button'])}</button>
  </div>
</form>"""
    else:
        form = ("<!-- Newsletter slot: set newsletter_form_url in src/site.json to render a plain POST form here. "
                "TODO(Niki): choose a provider (see REDESIGN_PLAN.md §6). -->")
    return f"""<section class="section" id="subscribe" aria-labelledby="subscribe-h">
  <div class="container">
    <div class="subscribe-band">
      <h2 id="subscribe-h">{esc(t['subscribe_heading'])}</h2>
      <p>{esc(t['subscribe_text'])}</p>
      {feeds}
      {form}
    </div>
  </div>
</section>"""


def d_email(site: Site, page: Page, arg: str) -> str:
    return obf_email(site.cfg, arg or site.t(page.lang)["email_label"])


def d_include(site: Site, page: Page, arg: str) -> str:
    """{{include:now.html}} — the part of another same-language page between
    <!-- include:start --> and <!-- include:end -->."""
    other = site.by_key.get((page.lang, arg.strip()))
    if not other:
        raise KeyError(f"{page.src}: include target {arg} not found")
    m = re.search(r"<!-- include:start -->(.*?)<!-- include:end -->", other.body, re.S)
    return m.group(1).strip() if m else ""


def d_partial(site: Site, page: Page, arg: str) -> str:
    """{{partial:mine-cart-diagram}} — src/_partials/<name>.<lang>.html"""
    path = SRC / "_partials" / f"{arg.strip()}.{page.lang}.html"
    return site.directives(page, path.read_text(encoding="utf-8").strip())


DIRECTIVES = {
    "include": d_include,
    "partial": d_partial,
    "work": d_work_list,
    "work-count": d_work_count,
    "log-latest": d_log_latest,
    "log-index": d_log_index,
    "notes": d_notes_list,
    "notes-section": d_notes_section,
    "subscribe": d_subscribe,
    "email": d_email,
}


if __name__ == "__main__":
    Site(preview="--preview" in sys.argv).build()
