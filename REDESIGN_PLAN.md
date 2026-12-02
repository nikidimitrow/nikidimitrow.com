# Redesign plan — nikidimitrow.com

Status: **approved 2026-12-02 (all decisions as proposed) and implemented** — see README.md for how to publish.
Branch: `redesign/ui-pass` (base `develop`).

---

## 1. Stack findings

| Area | What is there today |
|---|---|
| Generator | None. 22 hand-written HTML files (11 EN at root, 11 BG in `/bg/`), plus `404.html`. No build step, no `package.json`. |
| Hosting | GitHub Pages (`CNAME` = nikidimitrow.com, `.nojekyll`). **No server-side redirects** are available, so redirects have to be HTML stubs. |
| CSS | One file, `assets/css/main.css` (~1,600 lines), custom properties, with WCAG ratios documented in comments. |
| Fonts | Self-hosted **Inter** and **JetBrains Mono** (latin + cyrillic woff2). That is two families; the brief allows at most one. |
| Palette | Neutral scale + `--accent` + three domain colours (`--domain-geo`, `--domain-dual`, `--domain-data`). That is more than "one accent". |
| Theme | Already done: light by default, `prefers-color-scheme` on first visit, Auto → Light → Dark toggle, `localStorage` wrapped in try/catch, inline anti-flash script in `<head>`. **Keep it.** Only the layout around it changes. |
| JS | `assets/js/main.js`: mobile nav, obfuscated e-mail, project/series filter buttons, copy-link, theme toggle. No trackers or third-party embeds. |
| i18n | Mirrored files: `/x.html` ↔ `/bg/x.html`. `lang` and `hreflang` (en/bg/x-default) are set on every page. Header, footer and meta are duplicated by hand in all 22 files. |
| Feed | `feed.xml` is **Atom** (not RSS 2.0), written by hand, titled "Notes". It contains one placeholder entry ("Notes Index (Drafts in Progress)") and no real posts. |
| Notes | 5 files under `notes/drafts/`, all `noindex`, `Status: DRAFT`, `Date: [DATE]`, plus `notes/post-template.html` (has inline-math markup but **no KaTeX is loaded**). `robots.txt` disallows `/notes/drafts/`. |
| Tooling | `tools/generate_og_and_icons.py` (Pillow + Playwright, writes `og-en/og-bg.png`), `tools/download_fonts.py`. |
| SEO | `sitemap.xml` covers the 20 EN/BG pages. Canonicals and OG/Twitter meta are on every page. |

### Facts that change the brief

1. **The main nav already has 6 items, not 10:** Projects · Research · Notes · About · Consulting · Contact. Focus, Lab and Now are only in the footer. The IA work is still needed (rename, merge, add Build Log), but it is a reshuffle, not a cut.
2. **There are zero published notes.** All five ("What should we measure next?", "Kriging is a Gaussian process", "Mining a library", "INT8 on Jetson Orin Nano", "From ISO 26262 to AI in the field") are drafts with no date. So "Latest Notes — published only" will be **empty** on launch. The plan below hides the section when it has no entries and shows a one-line "First notes coming — subscribe" instead. That line is not a "coming soon" card.
3. **No project links to a real repo, dataset or Space.** The only outbound link is the GitHub profile. Every artifact link becomes a `TODO(Niki)` placeholder.
4. **Defence wording already on the site** goes against hard rule 3: "Open to vetted defense & dual-use collaborations" appears in the footer of every page and on Contact and Consulting, and Focus says "Open to vetted defense collaborations". I propose removing these lines and keeping the factual **dual-use policy paragraph** from Focus (sensing/perception only, nothing weapon-related or covered by EU 2021/821), moved to About. → *Decision D3.*
5. The theme toggle, skip link, focus styles, `hreflang`, OG images and print styles exist already. Task 8 is mostly alignment, not new build work.

---

## 2. Key technical decision: add a tiny generator? (D1)

The new requirements are: `draft: true` filtering, three feeds, a Build Log index grouped by phase, "latest N" lists on the home page, one config variable for the newsletter, and EN/BG parity across roughly 40 pages. By hand, every new Build Log entry would mean editing about 6 files per language (entry, index, home, three feeds, sitemap). That will drift within a month.

**Recommendation: a single stdlib-only Python script, `tools/build.py`** (no pip installs; Python is already used in `tools/`).

- Sources live in `src/`: page bodies as HTML fragments with a small front-matter header (`title`, `date`, `lang`, `series`, `issue`, `draft`, `subsystems`, `phase`, `translation_of`…). Shared header/footer/head are rendered from one `src/_layout.html`, so there is **one place** for nav, footer, meta and `hreflang`.
- Output is written to the repo root at the same paths as today and **committed**. GitHub Pages keeps serving static files: no CI and no Actions needed. If the script is ever deleted, the site still works.
- The build produces the listings, the three Atom feeds, `sitemap.xml` and the redirect stubs.
- `site.json` holds config, including `newsletter_form_url: ""`.

**Alternatives:** Eleventy (Node toolchain, the most flexible) or Hugo (single binary, fast, but the templating is unfriendly). Both are heavier than the problem needs. The other option is staying hand-written: zero tooling, but parity and feeds will rot.

The rest of this plan assumes **D1 = Python generator**. If you prefer to stay hand-written, everything still applies; I would add a `CHECKLIST.md` for publishing instead.

---

## 3. Proposed IA

Main nav (both languages): **Work · Build Log · Notes · Lab · About · Contact**
BG: **Проекти · Дневник · Бележки · Лаборатория · За мен · Контакт** — `TODO(Niki): check BG`. "Дневник на изграждането" is too long for a nav item, so I propose "Дневник". Is "Проекти" fine for *Work*, or do you want "Работа"?

Footer: Now · Consulting · RSS (All / Notes / Build Log) · Newsletter (only if configured) · GitHub · e-mail · language switch.

### URL map

| Page | New URL (EN / BG) | Notes |
|---|---|---|
| Home | `/` · `/bg/` | restructured |
| Work index | `/work/` · `/bg/work/` | filterable list |
| Case study | `/work/<slug>.html` · `/bg/work/<slug>.html` | one page per project |
| Build Log index | `/build-log/` · `/bg/build-log/` | grouped by phase |
| Build Log entry | `/build-log/NN-<slug>.html` | `00-the-stand.html` is a draft and not built into listings |
| Notes index | `/notes.html` · `/bg/notes.html` | **URL kept** |
| Note | `/notes/<slug>.html` | drafts stay in `notes/drafts/` (already disallowed in robots) |
| Lab | `/lab.html` · `/bg/lab.html` | **URL kept**, content becomes an experiments index |
| About | `/about.html` | gains Focus + dual-use policy + Now summary + Consulting summary |
| Now | `/now.html` | **kept as a page**, linked from About + footer only |
| Consulting | `/consulting.html` | **kept**, footer + About only |
| Contact | `/contact.html` | kept |
| Work with me | `/work-with-me.html` · `/bg/work-with-me.html` | unlinked, `noindex`, not in sitemap |

### Redirect map (HTML stubs: `<meta http-equiv="refresh">` + `rel=canonical` + a visible link)

| Old | → New |
|---|---|
| `/projects.html` | `/work/` |
| `/projects.html#visdrone` | `/work/visdrone-int8.html` * |
| `/projects.html#geofond` | `/work/national-geofond-dataset.html` * |
| `/projects.html#bo-drilling` | `/work/drilling-bayesian-optimization.html` * |
| `/projects.html#deposits-llm` | `/work/mineral-deposits-from-literature.html` * |
| `/projects.html#pxrf-icp` | `/work/pxrf-to-icp.html` * |
| `/projects.html#automated-mineralogy` | `/work/low-cost-automated-mineralogy.html` * |
| `/projects.html#drone-mag` | `/work/drone-magnetometry.html` * |
| `/focus.html` (+ `#geo-ai`, `#dual-use`) | `/about.html#focus` |
| `/research.html` | `/work/` (the three research artifacts are the E1/G1/G5 case studies' Artifacts sections) |
| same for every `/bg/…` page | `/bg/…` equivalents |

\* Meta refresh drops `#fragments`. The `projects.html` stub will carry a **6-line inline script** that maps the old anchor to the new case-study URL, with the meta refresh as the no-JS fallback. This is the one JS addition beyond the theme toggle, and it only runs on a redirect stub.

### Feeds (Atom, as today)

| Feed | URL | Content |
|---|---|---|
| All | `/feed.xml` (**existing URL kept**) | Notes + Build Log, EN |
| Notes only | `/notes/feed.xml` | published notes |
| Build Log only | `/build-log/feed.xml` | published entries |
| BG | `/bg/feed.xml` (+ per-section) | only if BG translations exist; otherwise omitted, not empty |

`feed.xml` changes meaning from "Notes" to "Everything". Anyone already subscribed gets a superset, so nothing breaks. The placeholder "Drafts in Progress" entry is removed. All feeds are advertised with `<link rel="alternate" type="application/atom+xml">` on every page; section pages also advertise their section feed. → *Decision D4: OK?*

---

## 4. Hero options (task 2)

All three avoid metrics, clients and defence language.

**A — preferred ★**
> **Autonomous field systems that know where they are — and when to stop.**
> Safety-critical edge AI for mines and the ground beneath them: from sensor to safety argument, built and measured in the open.

**B**
> **Ground autonomy for places with no signal and no second chance.**
> I'm a safety-critical systems architect building a small autonomous mine cart that maps the magnetic field beneath it, for ore and for unexploded ordnance.

**C**
> **From sensor to safety argument.**
> Edge AI and Geo AI for harsh, disconnected environments, built on 15+ years of ISO 26262 automotive practice and shown on real hardware, one build log at a time.

BG for A (`TODO(Niki): check BG`):
> **Автономни полеви системи, които знаят къде са — и кога да спрат.**
> Edge AI, критичен за безопасността, за мини и за земята под тях: от сензора до аргумента за безопасност, изграден и измерен публично.

The proof strip stays, but "7 open projects" becomes a count generated from the Work data, so it can't go stale. "15+ yrs" and "ISO 26262" stay as they are, since you wrote them.

---

## 5. Page-by-page plan (tasks 2–9)

**Home** — in order: Hero (A) → Flagship mine cart (what it is, inline SVG of A53 Linux/ROS 2 ↔ M7 Zephyr ↔ ESP32-C3 monitor ↔ GateMate FPGA monitor ↔ RM3100, ore/UXO modes, link to Build Log) → Latest Build Log (2–3; hidden while none are published, showing "Build Log #0 in progress" + feed link) → Selected Work (3 cards: mine cart, VisDrone INT8, Drilling BO; no thumbnails) → Latest Notes (published only; see finding 2) → About strip → Subscribe. The "One stack, two missions" section shrinks to one line linking to the drone-magnetometry case study. The "Two domains" cards and the full roadmap list are removed (the roadmap lives on `/work/`).

**Work** — one template: status badge (planned / in progress / done; "building" becomes "in progress") · Problem · Constraints (power / connectivity / safety / cost) · Approach · Results · **Safety & verification** (visually distinct block) · Artifacts · Related. Existing text is reused as is. Nothing in the current Results counts as a measured result (the VisDrone table is a *measurement plan*), so every Results block becomes "In progress" + `TODO(Niki)`. VisDrone keeps its targets table, still labelled as targets. Index: a compact list with domain chips **Geo AI / Edge AI / Safety** (multi-tag; the filter is the existing JS adapted). A new case study, **M1 Autonomous dual-use mine cart**, holds only the architecture stated in the brief; everything else is TODO.

**Build Log** — index grouped by phase with subsystem tags; entry template (goal · done · broke · numbers · next + optional media); `#0 "The stand: why a mine cart"` written as a **draft** (`draft: true`, kept out of listings, feeds and sitemap, `noindex`) in EN and BG. Phase names: `TODO(Niki)`. I'll suggest Phase 0 "Stand & bring-up", but I won't invent the 24-month phase plan.

**Notes** — reading layout (~68ch, line-height 1.7, footnotes styled with `<sup>`/`<ol class="footnotes">` back-links, code blocks). **No KaTeX for now.** No published note contains math. The Kriging draft will need it, so the template gets an opt-in `math: true` flag that loads a **self-hosted** KaTeX only on that page. Series label + optional issue number. All 5 notes stay in `notes/drafts/` as drafts. Listing and feed show nothing until you flip `draft: false` and set a date. The BG notes index lists BG translations only, plus EN posts marked "(на английски)". → *Decision D5.*

**Lab** — experiments index: one line · repo/notebook link · hardware/software · status. Seed rows from existing work (VisDrone INT8 benchmark on Orin Nano, GP/BO drilling notebook, Geofond pipeline, RM3100 bring-up on the stand). Every link is `TODO(Niki)`. The current hardware-bench cards are folded into a short "Bench" sub-list at the bottom.

**About** — bio (unchanged) → Focus (merged from focus.html: Geo AI + resilient edge bullets, re-aimed at ground autonomy) → dual-use policy paragraph → **Now** (dated excerpt + link to /now.html) → Consulting (2 lines + link) → contact.

**Subscribe** — RSS links (all / notes / build log) + newsletter slot rendered only when `site.json → newsletter_form_url` is non-empty, as a plain HTML `<form action=… method=post>` (no provider JS, no iframe).

**Visual** — keep the light/dark system. Collapse the three domain colours into the neutral scale (tags become outlined neutral chips; status uses text + a shape, not colour alone). One accent (`#0369A1` light / `#38BDF8` dark, AA already measured). Drop JetBrains Mono for the system `ui-monospace` stack, keeping Inter as the one font family. Consistent 4/8-based spacing scale. Diagrams use `currentColor`/CSS vars. OG images: extend the existing script to output one per page type (home, work, build-log, notes) × EN/BG.

**Work with me** — unlinked stub: system summary · safety-case approach · flagship + code links · CV download slot · contact. All TODO.

### Commit sequence (after approval)
0. `build: add stdlib Python generator, layout, site.json` (output byte-identical-ish to today)
1. IA + nav + redirects · 2. Home · 3. Work · 4. Build Log + feed · 5. Notes + draft mechanism + feeds · 6. Lab · 7. Subscribe slot · 8. Visual alignment + OG · 9. Work-with-me stub · 10. sitemap/robots/404 sweep

---

## 6. Newsletter options (task 7) — your choice, nothing will be signed up

| Option | Fit | Trade-offs |
|---|---|---|
| **Buttondown** (recommended) | Plain HTML form POST, markdown, can send from RSS automatically, privacy-friendly defaults | Paid beyond the free tier; small company |
| Substack | Built-in discovery network (as GeoAI Unpacked uses) | Wants you to publish *on* Substack; the embed is an iframe with tracking; content would be duplicated |
| Ghost (Pro or self-hosted) | Full ownership | A second site to run; overkill next to a static site |
| Listmonk (self-hosted) | Free, no third party | Needs a server + SMTP provider |
| Kit / Mailchimp | Mature | Marketing-oriented, heavy tracking by default; doesn't fit the tone |

Whichever you pick, the integration is: paste the form action URL into `site.json`, rebuild. Your privacy note on the site (if any) needs a line about it — `TODO(Niki)`.

---

## 7. Decisions needed from you

- **D1** Python generator (recommended) vs. stay hand-written vs. Eleventy/Hugo.
- **D2** Hero option: A (preferred), B or C.
- **D3** Remove "Open to vetted defense & dual-use collaborations" everywhere and keep only the factual dual-use policy paragraph in About?
- **D4** `/feed.xml` becomes "all content" (Notes + Build Log)?
- **D5** BG notes index lists EN-only posts with an "(на английски)" marker, or hides them?
- **D6** Is the drone magnetometry project (B1) superseded by the mine cart's RM3100 payload, or does it stay as a separate planned case study? (The plan assumes it stays and is linked in one line from home.)
- **D7** BG nav labels: "Проекти" vs "Работа" for Work, "Дневник" for Build Log.
