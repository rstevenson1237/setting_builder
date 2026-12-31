#!/usr/bin/env python3
"""Builds the static, hyperlinked web view of setting/ into an output directory.

Usage: python3 tools/build_site.py [--out _site]

Pure standard library - no external dependencies. Every page is a plain
static .html file with relative links, so the output works unmodified from
any subpath (a GitHub Pages project site included) and from a local
`file://` open. Run tools/build_pdf.py afterwards (or before - order does
not matter) to add the downloadable PDF into the same output directory.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import shutil
from pathlib import Path

import campaign
import kdl
import playbooks
import schema_graph
import site_common as sc
import tabletop
import templates as tp

ROOT = sc.ROOT
ASSETS_SRC = Path(__file__).resolve().parent / "site_assets"
# Applies the theme chosen in the header (app.js) before the page is drawn, so it never flashes the default.
THEME_SCRIPT = ('var t; try { t = localStorage.getItem("setting-theme"); } catch (e) {}'
                ' if (!t || t === "system") { t = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"; }'
                ' document.documentElement.setAttribute("data-theme", t);')
# The dice roller (assets/dice-overlay.js) loads on first use; this is the one place its three.js version is set.
THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.150.1/build/three.module.js"

# Pages that are not one setting file: the index, the checklists and the schema reference.
TAIL_LINKS = [
    ("lookup.html", "Index"),
    ("checklists.html", "Review Checklists"),
    ("patterns.html", "Schema Reference"),
]


def campaign_pages() -> list[tuple[str, str, list[tuple[campaign.Line, str]]]]:
    """A page for each chapter of the campaign rules, in their order: its path, name and lines."""
    if not campaign.NOTES.exists():
        return []
    return [(f"campaign/{sc.slugify(name)}.html", name, lines) for name, lines in campaign.chapters()]


def playbook_pages() -> list[tuple[str, str, Path]]:
    """A page for each class playbook: its path, class name and source file."""
    return [(f"class/{sc.slugify(path.stem)}.html", name, path) for path, name in playbooks.playbooks()]


def playbook_pdf(page: str) -> str:
    """Where build_pdf.py prints a class's playbook, beside its page."""
    return page.replace(".html", ".pdf")


# The referee's pages: kept in the browser that opens them (assets/referee.js), never in setting/.
REFEREE_PAGES = [("referee.html", "Campaign Log"), ("party.html", "Party"), ("party-treasure.html", "Treasure"),
                 ("hirelings.html", "Hirelings")]


def nav_links(setting: sc.Setting) -> list[tuple[str, str]]:
    """Home, then a page for each table of the schema and each prose file, in the order
    Setting_Schema.md gives them: a table added there appears here without an edit."""
    links = [("index.html", "Home")]
    for slug, ts in setting.pages().items():
        links.append((f"{slug}.html", re.sub(r" [IVX]+$", "", ts[0].name)))
    links += [(f"{p.slug}.html", p.title.split(" of ")[0]) for p in setting.prose]
    return links + TAIL_LINKS


# The judgement-check checklists rendered on checklists.html are parsed straight out of
# these templates' own Instructions sections, so the site never carries a second copy of
# wording that could drift from templates/checks/*_Judgement_Check.md.
CHECKLIST_SOURCES = [(f"templates/checks/{p.name}", p.stem.replace("_", " "), p.stem.split("_")[0].lower())
                     for p in sorted((ROOT / "templates" / "checks").glob("*_Judgement_Check.md"))]


# ---------------------------------------------------------------------------
# Schema reference: patterns/*_Schema.md, shared schemas first, drawn as a graph by
# schema_graph.py. It reads the framework rather than setting/, so it builds whatever
# setting/ holds.
# ---------------------------------------------------------------------------

def pdf_filename(setting: sc.Setting) -> str:
    return f"{sc.slugify(setting.name)}.pdf"


# ---------------------------------------------------------------------------
# Link resolver
# ---------------------------------------------------------------------------

class SiteLinkResolver(sc.LinkResolver):
    def target(self, kind: str, *args) -> tuple[str, str | None]:
        """Return (site-root-relative file path, anchor-or-None) for a target."""
        if kind == "location":
            region, num = args
            return f"region/{region}/{num}.html", None
        if kind == "region":
            (code,) = args
            return f"region/{code}/index.html", None
        if kind == "entry":
            table, title = args
            return f"{sc.slugify(re.sub(r' [IVX]+$', '', table))}.html", sc.anchor_id(kind, table, title)
        if kind == "table":
            (name,) = args
            return f"{sc.slugify(re.sub(r' [IVX]+$', '', name))}.html", sc.anchor_id(kind, name)
        if kind == "rule":
            chapter, anchor = campaign.rules()[args[0]]
            return f"campaign/{sc.slugify(chapter)}.html", anchor
        raise ValueError(f"unknown link kind {kind!r}")

    def href(self, kind: str, *args) -> str | None:
        *target_args, current_page = args
        file_path, anchor = self.target(kind, *target_args)
        current_dir = os.path.dirname(current_page)
        rel = os.path.relpath(file_path, current_dir) if current_dir else file_path
        rel = rel.replace(os.sep, "/")
        return f"{rel}#{anchor}" if anchor else rel


RESOLVER = SiteLinkResolver()


def rel_asset(current_page: str, asset_path: str) -> str:
    current_dir = os.path.dirname(current_page)
    rel = os.path.relpath(asset_path, current_dir) if current_dir else asset_path
    return rel.replace(os.sep, "/")


# ---------------------------------------------------------------------------
# HTML page shell
# ---------------------------------------------------------------------------

def render_inline(text: str, setting: sc.Setting, current_page: str, skip_location: str | None = None,
                   no_links: bool = False) -> str:
    return sc.render_inline(text, setting, RESOLVER, current_page, skip_location=skip_location, no_links=no_links)


def active(on: bool) -> str:
    return ' class="active"' if on else ""


def nav_group(label: str, items: str, open_: bool, head_href: str | None = None, current: bool = False) -> str:
    """A sidebar group that opens to its items. With a `head_href` the label is itself a link, so
    the group's own page is one click away and the arrow only opens the list."""
    state = str(open_).lower()
    if head_href:
        head = (f'<a href="{head_href}"{active(current)}>{label}</a>'
                f'<button class="dropdown-toggle" aria-expanded="{state}" aria-label="Show {html.escape(label)}">'
                '<span aria-hidden="true">▾</span></button>')
    else:
        head = (f'<button class="dropdown-toggle dropdown-label" aria-expanded="{state}">'
                f'{label} <span aria-hidden="true">▾</span></button>')
    return (f'<li class="nav-dropdown{" open" if open_ else ""}"><div class="nav-head">{head}</div>'
            f'<ul class="dropdown-menu">{items}</ul></li>')


def nav_html(setting: sc.Setting, current_page: str) -> str:
    links = nav_links(setting)
    setting_items = "".join(
        f'<li><a href="{rel_asset(current_page, href)}"{active(href == current_page)}>{label}</a></li>'
        for href, label in links[1:])
    entries = [f'<li><a href="{rel_asset(current_page, "index.html")}"{active(current_page == "index.html")}>Home</a></li>',
               nav_group("Setting", setting_items, any(h == current_page for h, _ in links[1:]))]
    if chapters := campaign_pages():
        entries.append(nav_group("Campaign", "".join(
            f'<li><a href="{rel_asset(current_page, href)}"{active(href == current_page)}>{html.escape(name)}</a></li>'
            for href, name, _ in chapters), current_page.startswith("campaign/")))
    entries.append(nav_group("Referee", "".join(
        f'<li><a href="{rel_asset(current_page, href)}"{active(href == current_page)}>{name}</a></li>'
        for href, name in REFEREE_PAGES), current_page in dict(REFEREE_PAGES)))
    if classes := playbook_pages():
        entries.append(nav_group("Classes", "".join(
            f'<li><a href="{rel_asset(current_page, href)}"{active(href == current_page)}>{html.escape(name)}</a></li>'
            for href, name, _ in classes), current_page.startswith("class/")))
    for code in setting.region_order:
        region = setting.regions[code]
        locations = "".join(
            f'<li><a href="{RESOLVER.href("location", code, num, current_page)}"'
            f'{active(current_page == f"region/{code}/{num}.html")}>{loc.code} {html.escape(loc.name)}</a></li>'
            for num, loc in sorted(region.locations.items()))
        entries.append(nav_group(f"{code} {html.escape(region.name)}", locations,
                                 current_page.startswith(f"region/{code}/"),
                                 head_href=RESOLVER.href("region", code, current_page),
                                 current=current_page == f"region/{code}/index.html"))

    pdf_rel = rel_asset(current_page, pdf_filename(setting))
    search_rel = rel_asset(current_page, "search-index.json")

    return f"""
<header class="site-header">
  <div class="header-bar">
    <button class="nav-toggle" aria-label="Toggle navigation" aria-controls="site-nav" aria-expanded="true">
      <span></span><span></span><span></span>
    </button>
    <a class="brand" href="{rel_asset(current_page, 'index.html')}">{html.escape(setting.name)}</a>
    <div class="dice-pill" role="group" aria-label="Dice roller"></div>
    <div class="theme-chooser"></div>
  </div>
</header>
<nav class="site-nav" id="site-nav" aria-label="Site">
  <div class="nav-search">
    <input type="search" id="site-search" placeholder="Search the setting…" autocomplete="off"
           data-index="{search_rel}">
    <ul id="search-results" class="search-results" hidden></ul>
  </div>
  <ul class="nav-list">
    {''.join(entries)}
    <li><a class="pdf-link" href="{pdf_rel}" download>⬇ Download PDF</a></li>
  </ul>
</nav>
"""


def alone_header(setting: sc.Setting) -> str:
    return f"""
<header class="site-header">
  <div class="header-bar">
    <span class="brand">{html.escape(setting.name)}</span>
    <div class="dice-pill" role="group" aria-label="Dice roller"></div>
    <div class="theme-chooser"></div>
  </div>
</header>
"""


def page_shell(setting: sc.Setting, current_page: str, title: str, body: str, description: str = "",
               extra_scripts: list[str] | None = None, extra_styles: list[str] | None = None, footer_note: str = "", main_class: str = "page",
               alone: bool = False) -> str:
    """One page of the site. A page that stands `alone` leads nowhere into the setting: it has the name, the dice and the theme."""
    css_rel = rel_asset(current_page, "assets/style.css")
    js_rel = rel_asset(current_page, "assets/app.js")
    shim_rel = rel_asset(current_page, "assets/cannon-shim.js")
    if not shim_rel.startswith("."):
        shim_rel = "./" + shim_rel  # import-map addresses must be ./, ../ or absolute
    full_title = f"{title} — {setting.name}" if title != setting.name else title
    desc = html.escape(description or setting.outline[:200])
    style_tags = "".join(f'<link rel="stylesheet" href="{rel_asset(current_page, s)}">' for s in (extra_styles or []))
    extra_tags = "".join(f'<script src="{rel_asset(current_page, s)}"></script>' for s in (extra_scripts or []))
    footer = footer_note or f"{html.escape(setting.name)} — generated from <code>setting/</code> by <code>tools/build_site.py</code>."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{desc}">
<script>{THEME_SCRIPT}</script>
<link rel="stylesheet" href="{css_rel}">{style_tags}
<script type="importmap">{{"imports": {{"three": "{THREE_URL}", "cannon": "{shim_rel}"}}}}</script>
</head>
<body{' class="alone"' if alone else ''} data-cites="{rel_asset(current_page, 'cites.json')}" data-setting="{sc.slugify(setting.name)}">
<a class="skip-link" href="#content">Skip to content</a>
{nav_html(setting, current_page) if not alone else alone_header(setting)}
<div class="site-body">
<main class="{main_class}" id="content" tabindex="-1">
{body}
</main>
<footer class="site-footer">
  <p>{footer if not alone else html.escape(setting.name)}</p>
</footer>
</div>
<script src="{js_rel}"></script>
<script src="{rel_asset(current_page, 'assets/referee.js')}"></script>
{f'<script src="{rel_asset(current_page, "assets/time.js")}"></script>' if not alone else ""}
{extra_tags}
</body>
</html>
"""


def write_page(out_dir: Path, page_path: str, html_text: str) -> None:
    dest = out_dir / page_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html_text, encoding="utf-8")


def section(title: str, body: str, anchor: str | None = None) -> str:
    id_attr = f' id="{anchor}"' if anchor else ""
    return f'<section class="doc-section"{id_attr}><h2>{html.escape(title)}</h2>{body}</section>'



def connections_list(lines: list[str]) -> str:
    return f'<ul class="connection-list">{"".join(f"<li>{html.escape(l)}</li>" for l in lines)}</ul>' if lines else ""


# ---------------------------------------------------------------------------
# Page builders
# ---------------------------------------------------------------------------

def build_index(setting: sc.Setting, out: Path) -> None:
    page = "index.html"
    body = [f'<h1>{html.escape(setting.name)}</h1>']
    if setting.tagline:
        body.append(f'<p class="tagline">{html.escape(setting.tagline)}</p>')
    body.append(f'<p class="outline">{render_inline(setting.outline, setting, page)}</p>')
    if setting.calendar:
        body.append(f'<p><strong>Calendar:</strong> {render_inline(setting.calendar, setting, page)}</p>')

    cards = []
    for href, label in nav_links(setting)[1:]:
        cards.append(f'<a class="card" href="{rel_asset(page, href)}">{label}</a>')
    body.append(f'<div class="card-grid">{"".join(cards)}</div>')

    region_rows = []
    for code in setting.region_order:
        r = setting.regions[code]
        href = RESOLVER.href("region", code, page)
        region_rows.append(
            f'<a class="region-row" href="{href}">'
            f'<div class="region-code">{code}</div>'
            f'<div><div class="region-name">{html.escape(r.name)} '
            f'<span class="badge badge-{r.rating.lower()}">{r.rating} {r.die}</span></div>'
            f'<div class="region-blurb">{render_inline(r.gazetteer_blurb, setting, page, no_links=True)}</div></div>'
            f'</a>'
        )
    body.append(section("Regions", f'<div class="region-list">{"".join(region_rows)}</div>'))

    body.append(section("Region Connections", connections_list(sc.join_lines(setting))))
    if sheets := sc.sheets_html(sc.maps_fit_sheet, (setting, RESOLVER, page)):
        body.append(section("Sheets", sheets))
    if side := sc.section_html():
        body.append(section("Elevation", side))

    write_page(out, page, page_shell(setting, page, setting.name, "\n".join(body)))


def build_tables(setting: sc.Setting, out: Path) -> None:
    """One page per group of schema tables, and one per prose file."""
    for slug, ts in setting.pages().items():
        page = f"{slug}.html"
        title = re.sub(r" [IVX]+$", "", ts[0].name)
        render = lambda text, page=page: render_inline(text, setting, page)
        if len(ts) == 1:
            inner = sc.table_html(ts[0], render, setting=setting)
        else:
            inner = "".join(sc.table_html(t, render, t.heading or t.name, setting=setting) for t in ts)
        write_page(out, page, page_shell(setting, page, title, f"<h1>{html.escape(title)}</h1>{inner}"))
    for p in setting.prose:
        page = f"{p.slug}.html"
        render = lambda text, page=page: render_inline(text, setting, page)
        body = f"<h1>{html.escape(p.title)}</h1>{sc.prose_html(p.text, render)}"
        write_page(out, page, page_shell(setting, page, p.title, body))


def campaign_html(lines: list[tuple[campaign.Line, str]]) -> str:
    """A chapter's lines: each heading one level down from the file's, anchored by the name a
    `(Rule: Name)` citation gives it, bullets nested by their tiers, steps numbered and tables as tables."""
    out, depth = [], -1
    rows: list[str] = []
    steps: list[str] = []
    for i, (line, name) in enumerate(lines):
        nxt = lines[i + 1][0].kind if i + 1 < len(lines) else ""
        if line.kind == "row":
            rows.append(line.text)
            if nxt != "row":
                out.append("</li></ul>" * (depth + 1))
                depth = -1
                for table in campaign.tables([campaign.Line("row", 0, r) for r in rows]):
                    head = "".join(f"<th>{html.escape(c)}</th>" for c in table[0])
                    body = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in table[1:])
                    out.append(f'<div class="table-scroll"><table class="data-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
                rows = []
            continue
        if line.kind == "step":
            steps.append(line.text.split(" ", 1)[1] if " " in line.text else "")
            if nxt != "step":
                out.append("</li></ul>" * (depth + 1))
                depth = -1
                out.append("<ol>" + "".join(f"<li>{html.escape(t)}</li>" for t in steps) + "</ol>")
                steps = []
            continue
        if line.kind == "bullet":
            if line.level > depth:
                out.append("<ul><li>" * (line.level - depth))
            else:
                out.append("</li></ul>" * (depth - line.level) + "</li><li>")
            out.append(html.escape(line.text))
            depth = line.level
            continue
        out.append("</li></ul>" * (depth + 1))
        depth = -1
        if line.kind == "heading":
            n = line.level - 1
            out.append(f'<h{n} id="{campaign.anchor(name)}">{html.escape(line.text)}</h{n}>')
        elif campaign.is_box(line):
            out.append(f'<p class="readaloud referee-notes">{html.escape(line.text.strip("*"))}</p>')
        else:
            out.append(f"<p>{html.escape(line.text)}</p>")
    out.append("</li></ul>" * (depth + 1))
    return "".join(out)


def build_campaign(setting: sc.Setting, out: Path) -> None:
    """campaign/: the rules the setting is written against, a page a chapter."""
    for page, name, lines in campaign_pages():
        write_page(out, page, page_shell(setting, page, name, f"<h1>{html.escape(name)}</h1>{campaign_html(lines)}"))


def build_playbooks(setting: sc.Setting, out: Path) -> None:
    """class/: each class playbook as its printed sheets."""
    for page, name, path in playbook_pages():
        article = "an" if path.stem[0] in "AEIOU" else "a"
        links = (f'<p class="playbook-links"><a href="{rel_asset(page, playbook_pdf(page))}" download>⬇ Playbook (PDF)</a>'
                 f' · <a href="{rel_asset(page, "party.html")}#new={path.stem}">Make {article} {html.escape(path.stem)}</a></p>')
        body = f'{links}<div class="playbook">{playbooks.render(path)}</div>'
        write_page(out, page, page_shell(setting, page, name, body, extra_styles=["assets/playbook.css"],
                                         main_class="page playbook-page"))


def hire_data(setting: sc.Setting) -> dict:
    """What Recruitment needs: each hireling's wage in Procedures.md, the SAFE regions with their
    Difficulty die, and the classes a recruit may have."""
    wages = next((t for t in sc.read_tables(sc.SETTING / "Procedures.md") if t.header[0] == "Hireling"), None)
    return {"wages": [{"job": r[0], "wage": r[1]} for r in wages.rows] if wages else [],
            "regions": [{"code": r.code, "name": r.name, "die": r.die}
                        for r in setting.regions.values() if r.rating.upper() == "SAFE"],
            "classes": [path.stem for _, _, path in playbook_pages()]}


def build_referee(setting: sc.Setting, out: Path) -> None:
    """The referee's pages, drawn in the browser by assets/referee.js from what it keeps there.
    party.html and player.html carry each class and the rules its tooltips explain as data, for their character sheets;
    hirelings.html carries what Recruitment needs."""
    import json

    for page, name in REFEREE_PAGES + [("player.html", "Your character")]:
        data, alone = "", page == "player.html"
        if page in ("party.html", "player.html"):
            classes = [playbooks.sheet_data(path) | {"page": href, "pdf": playbook_pdf(href)}
                       for href, _, path in playbook_pages()]
            data = json.dumps({"classes": classes, "rules": playbooks.rules_data()}).replace("</", "<\\/")
            data = f'<script type="application/json" id="class-data">{data}</script>'
        elif page == "hirelings.html":
            data = f'<script type="application/json" id="hire-data">{json.dumps(hire_data(setting))}</script>'
        body = (f'<h1>{name}</h1><div id="referee-app" data-view="{page[:-5]}">'
                '<p class="hint">This page needs JavaScript; what it holds is kept in this browser.</p></div>' + data)
        write_page(out, page, page_shell(setting, page, name, body, "A character sheet." if alone else "", alone=alone))


def render_static_inline(text: str) -> str:
    """Escape plain reference text and turn `backticked` spans into <code>, without
    touching setting cross-reference syntax - these checklists aren't setting content."""
    escaped = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def parse_checklist_source(rel_path: str) -> dict:
    """Pull the Purpose blurb and the Instructions checklist bullets out of a
    templates/checks/*_Judgement_Check.md file - the bullets are the checklist itself,
    each written as "- **Title** - description"."""
    text = (ROOT / rel_path).read_text(encoding="utf-8")
    purpose = re.search(r"## Purpose\n(.*?)\n##", text, re.S).group(1).strip()
    instructions = re.search(r"## Instructions\n(.*?)\n## Template", text, re.S).group(1).strip()

    intro_lines = []
    items = []
    for line in instructions.splitlines():
        line = line.strip()
        if not line:
            continue
        bullet = re.match(r"-\s+\*\*(.+?)\*\*\s*-\s*(.*)", line)
        if bullet:
            items.append((bullet.group(1), bullet.group(2)))
        elif not items:
            intro_lines.append(line)

    return {"purpose": purpose, "intro": " ".join(intro_lines), "items": items}


def build_lookup(setting: sc.Setting, out: Path) -> None:
    """Where each setting entry turns up: every location whose tables name it."""
    page = "lookup.html"
    body = ["<h1>Index</h1>", '<p class="hint">Every setting entry the region tables name, with each location '
            "that names it and what there names it.</p>", sc.index_html(setting, RESOLVER, page)]
    write_page(out, page, page_shell(setting, page, "Index", "\n".join(body)))


def build_checklists(setting: sc.Setting, out: Path) -> None:
    page = "checklists.html"
    body = [
        "<h1>Review Checklists</h1>",
        '<p class="hint">Non-mechanical judgement checks for reviewing this setting by eye - '
        "<code>tools/validate_setting.py</code> catches structural breakage, these catch everything "
        "that still needs a human or model glance. Checked boxes are saved in this browser only, "
        "so they're a personal reading aid, not a shared record of results.</p>",
    ]
    for rel_path, title, slug in CHECKLIST_SOURCES:
        data = parse_checklist_source(rel_path)
        items_html = []
        for i, (item_title, desc) in enumerate(data["items"]):
            cb_id = f"{slug}-{i}"
            items_html.append(
                f'<li class="checklist-item"><label for="{cb_id}">'
                f'<input type="checkbox" id="{cb_id}" data-checklist-id="{cb_id}">'
                f'<span><strong>{render_static_inline(item_title)}</strong> — '
                f'{render_static_inline(desc)}</span></label></li>'
            )
        section_body = (
            f'<p>{render_static_inline(data["purpose"])}</p>'
            + (f'<p class="hint">{render_static_inline(data["intro"])}</p>' if data["intro"] else "")
            + f'<ul class="checklist">{"".join(items_html)}</ul>'
        )
        body.append(section(title, section_body, anchor=slug))

    write_page(out, page, page_shell(setting, page, "Review Checklists", "\n".join(body)))


def build_patterns(setting: sc.Setting, out: Path) -> None:
    """The schema explorer: a graph of every definition, and an entry for each. The model it
    runs on is embedded in the page, so it works from a `file://` open; without scripts the
    schema files are listed as written."""
    import json

    page = "patterns.html"
    graph = schema_graph.Graph()
    model = json.dumps(graph.model(), separators=(",", ":")).replace("</", "<\\/")
    plain = []
    for path in graph.paths:
        text = path.read_text(encoding="utf-8")
        title = (re.search(r"^#\s+(.+)$", text, re.M) or [None, path.stem])[1]
        prose = text.split("```")[0].split("\n", 1)[-1].strip()
        code = re.search(r"```kdl\n(.*?)```", text, re.S)
        inner = "".join(f"<p>{render_static_inline(par)}</p>" for par in prose.split("\n\n") if par.strip())
        if code:
            inner += f"<pre><code>{html.escape(code.group(1))}</code></pre>"
        plain.append(section(title, f'<div class="schema-block">{inner}</div>', anchor=path.stem.lower()))
    body = ('<div id="schema-explorer" class="sx"></div>'
            f'<script type="application/json" id="schema-data">{model}</script>'
            '<noscript><h1>Schema Reference</h1>' + "".join(plain) + '</noscript>')
    write_page(out, page, page_shell(setting, page, "Schema Reference", body,
                                     extra_scripts=["assets/schema-explorer.js"], main_class="page page-explorer"))


def table_file(code: str) -> str:
    return f"tabletop/{code}.json"


def table_links(page: str, code: str) -> str:
    """A region's maps for the virtual tabletop: opened there (app.js finds it beside this site), or as a file to open in it."""
    href = rel_asset(page, table_file(code))
    return (f'<p class="map-links"><a href="{href}" data-tabletop hidden>Open on the table</a>'
            f'<a href="{href}" download>⬇ Map file for the table</a></p>')


def build_tabletop(setting: sc.Setting, out: Path) -> None:
    """tabletop/[Code].json: each region's maps, keyed, for the virtual tabletop, and index.json, the list of them that a table set up with players fetches from."""
    passing = time_data(setting)
    import json

    listed = []
    for code in setting.region_order:
        if held := tabletop.region_file(setting, code, passing):
            (out / table_file(code)).parent.mkdir(exist_ok=True)
            (out / table_file(code)).write_text(json.dumps(held), encoding="utf-8")
            listed.append({"code": code, "name": held["name"], "maps": [{"id": m["id"], "name": m["name"]} for m in held["maps"]]})
    if listed:
        (out / table_file("index")).write_text(json.dumps({"format": "setting-tabletop-list", "setting": sc.slugify(setting.name), "regions": listed}), encoding="utf-8")


def build_region(setting: sc.Setting, out: Path, code: str) -> None:
    region = setting.regions[code]
    page = f"region/{code}/index.html"

    body = [
        f'<p class="breadcrumb"><a href="{rel_asset(page, "index.html")}">Home</a> / Regions / {code}</p>',
        f'<h1>{code} {html.escape(region.name)} '
        f'<span class="badge badge-{region.rating.lower()}">{region.rating} {region.die}</span></h1>',
        f'<p class="tagline">{render_inline(region.gazetteer_blurb, setting, page, no_links=True)}</p>',
    ]

    for label, text in region.fields:
        body.append(section(label, sc.field_html(text, lambda t: render_inline(t, setting, page))))
    render = lambda t: render_inline(t, setting, page)
    for label, lines in region.drawn:
        body.append(section(label, sc.inhabitants_html(setting, code, lines, render) if label == "Inhabitants"
                            else sc.field_html("\n".join("- " + l for l in lines), render)))

    for table_label, table_rows in region.tables:
        rows = "".join(
            f'<tr><td class="num">{n}</td><td>{render_inline(text, setting, page)}</td></tr>'
            for n, text in table_rows
        )
        table = f'<div class="table-scroll"><table class="data-table"><tbody>{rows}</tbody></table></div>'
        body.append(section(table_label, table))

    def loc_row(num: int) -> str:
        loc = region.locations[num]
        href = RESOLVER.href("location", code, num, page)
        weight = f'<span class="badge badge-weight-{loc.weight.lower()}">{loc.weight}</span>' if loc.weight else ""
        ltags = " · ".join(t.strip() for t in loc.tags.split(","))
        return (
            f'<a class="location-row" href="{href}" data-location="{loc.code}">'
            f'<span class="loc-code">{loc.code}</span>'
            f'<span class="loc-name">{html.escape(loc.name)} {weight}</span>'
            f'<span class="loc-tags">{html.escape(ltags)}</span>'
            f'</a>'
        )

    def loc_list(nums) -> str:
        return f'<div class="location-list">{"".join(loc_row(n) for n in nums)}</div>'

    if drawn := sc.drawn_html(code, sc.maps_fit_block, (setting, RESOLVER, page)):
        body.append(section("Map", f'{table_links(page, code) if (out / table_file(code)).exists() else ""}{drawn}'))
    body.append(section("Locations", loc_list(sorted(region.locations))))
    if lines := sc.connection_lines(code, setting):
        body.append(section("Connections", connections_list(lines)))

    write_page(out, page, page_shell(setting, page, f"{code} {region.name}", "\n".join(body)))


def build_location(setting: sc.Setting, out: Path, code: str, num: int) -> None:
    region = setting.regions[code]
    loc = region.locations[num]
    page = f"region/{code}/{num}.html"

    region_href = RESOLVER.href("region", code, page)
    body = [
        f'<p class="breadcrumb"><a href="{rel_asset(page, "index.html")}">Home</a> / '
        f'<a href="{region_href}">{code} {html.escape(region.name)}</a> / {loc.code}</p>',
    ]
    weight = f' <span class="badge badge-weight-{loc.weight.lower()}">{loc.weight}</span>' if loc.weight else ""
    tags = " · ".join(t.strip() for t in loc.tags.split(","))
    body.append(f'<h1>{loc.code} {html.escape(loc.name)}{weight}</h1>')
    body.append(f'<p class="tags">{html.escape(tags)}</p>')
    body.append(f'<p class="{sc.line_class("summary", "player-summary")}">{render_inline(loc.player_summary, setting, page, skip_location=loc.code)}</p>')
    body.append(f'<p class="referee-notes">{render_inline(loc.referee_notes, setting, page, skip_location=loc.code)}</p>')

    render = lambda v: render_inline(v, setting, page, skip_location=loc.code)
    people = sc.inhabitants(code)

    def feature(label: str, text: str) -> str:
        if props := people.get((loc.code, label)):      # their lines are in the box their name opens
            name, box = sc.inhabitant_html(setting, loc.code, props, render)
            return f'<li><span class="feature-label">{name}:</span> {render(text.partition(chr(10))[0])}{box}</li>'
        return f'<li><span class="feature-label">{html.escape(label)}:</span> {sc.feature_html(text, render)}</li>'

    feature_items = "".join(feature(label, text) for label, text in loc.features)
    body.append(f'<ul class="feature-list">{feature_items}</ul>')

    if loc.exits:
        exit_items = []
        for approach, ecode, ename in loc.exits:
            eregion = ecode.split(".")[0]
            enum = int(ecode.split(".")[1])
            href = RESOLVER.href("location", eregion, enum, page)
            exit_items.append(
                f'<li>{render_inline(sc.exit_text(loc.code, approach, ecode), setting, page, skip_location=loc.code)} '
                f'&rarr; <a href="{href}">{ecode} {html.escape(ename)}</a></li>'
            )
        body.append(section("Exits", f'<ul class="exit-list">{"".join(exit_items)}</ul>'))
    else:
        body.append(section("Exits", '<p class="hint">None.</p>'))
    body.append(f'<section class="doc-section ref-notes" data-location="{loc.code}" hidden></section>')

    write_page(out, page, page_shell(setting, page, loc.code + " " + loc.name, "\n".join(body)))


# ---------------------------------------------------------------------------
# Search index
# ---------------------------------------------------------------------------

def build_search_index(setting: sc.Setting, out: Path) -> None:
    import json

    entries = []
    for code in setting.region_order:
        region = setting.regions[code]
        entries.append({"title": f"{code} {region.name}", "url": RESOLVER.href("region", code, "index.html"),
                         "type": "Region"})
        for num, loc in sorted(region.locations.items()):
            entries.append({"title": f"{loc.code} {loc.name}", "url": RESOLVER.href("location", code, num, "index.html"),
                             "type": "Location"})
    for t in setting.tables:
        if t.kind == "roll":
            continue
        for e in t.entries:
            entries.append({"title": e.title, "url": RESOLVER.href("entry", t.name, e.title, "index.html"),
                            "type": t.name})
    for href, label in nav_links(setting):
        entries.append({"title": label, "url": href, "type": "Page"})
    for href, name, lines in campaign_pages():
        entries.append({"title": name, "url": href, "type": "Campaign"})
        entries += [{"title": rule, "url": f"{href}#{campaign.anchor(rule)}", "type": name}
                    for _, rule in lines if rule]
    entries += [{"title": name, "url": href, "type": "Class"} for href, name, _ in playbook_pages()]
    entries += [{"title": name, "url": href, "type": "Referee"} for href, name in REFEREE_PAGES]

    (out / "search-index.json").write_text(json.dumps(entries), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def build_cite_data(setting: sc.Setting, out: Path) -> None:
    """cites.json: what a citation opens in a box below it, with links relative to the site root."""
    import json

    render = lambda text: render_inline(text, setting, "index.html")
    (out / "cites.json").write_text(json.dumps(sc.cite_data(setting, render)), encoding="utf-8")


# The table a region's rating rolls as time passes (Designer Notes, Tracking Time).
TIME_TABLES = {"SAFE": "d6 Events", "WILD": "d6 Encounter", "DANGEROUS": "d6 Danger"}


def time_data(setting: sc.Setting) -> dict:
    """What the time tracker rolls: each region's Difficulty die and its rating's table, and the
    Playbook's Weather and Encounter distance, every table's rows as plain text by number."""
    plain = lambda text: html.unescape(re.sub(r"<[^>]+>", "", render_inline(text, setting, "index.html")))
    playbook = {title: {r[0]: plain(r[1]) for r in map(sc.split_row, rows.splitlines()[2:])}
                for title, rows in sc.quickref() if title in ("Weather", "Encounters")}
    regions = {}
    for code in setting.region_order:
        r = setting.regions[code]
        rows = dict(r.tables).get(TIME_TABLES[r.rating.upper()], [])
        regions[code] = {"name": r.name, "rating": r.rating.upper(), "die": int(r.die[1:]),
                         "rows": {str(n): plain(text) for n, text in rows}}
    return {"regions": regions, "weather": playbook.get("Weather", {}), "distance": playbook.get("Encounters", {})}


def build_time_data(setting: sc.Setting, out: Path) -> None:
    """time.json: what assets/time.js reads."""
    import json

    (out / "time.json").write_text(json.dumps(time_data(setting)), encoding="utf-8")


def build(out_dir: Path) -> sc.Setting:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    setting = sc.load_setting()

    assets_dest = out_dir / "assets"
    shutil.copytree(ASSETS_SRC, assets_dest)

    build_index(setting, out_dir)
    build_tables(setting, out_dir)
    build_campaign(setting, out_dir)
    build_playbooks(setting, out_dir)
    build_referee(setting, out_dir)
    build_lookup(setting, out_dir)
    build_checklists(setting, out_dir)
    build_patterns(setting, out_dir)
    build_tabletop(setting, out_dir)
    for code in setting.region_order:
        build_region(setting, out_dir, code)
        for num in setting.regions[code].locations:
            build_location(setting, out_dir, code, num)

    build_search_index(setting, out_dir)
    build_cite_data(setting, out_dir)
    build_time_data(setting, out_dir)
    (out_dir / ".nojekyll").write_text("")
    return setting


def build_patterns_only(out_dir: Path) -> None:
    """patterns.html alone, with no setting/ content loaded, so the schema reference
    builds before step 1."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    shutil.copytree(ASSETS_SRC, out_dir / "assets")
    build_patterns(sc.Setting(name="Schema Reference"), out_dir)


def check(setting: sc.Setting, out_dir: Path) -> list[str]:
    """What setting/ and the schema hold that the built pages do not show."""
    skip = {"patterns.html", "checklists.html"}
    text = " ".join(p.read_text(encoding="utf-8") for p in out_dir.rglob("*.html") if p.name not in skip)
    problems = sc.coverage(setting, text, lambda slug: (out_dir / f"{slug}.html").exists())
    import json
    graph = schema_graph.Graph()
    problems += [f"patterns.html: {p}" for p in graph.problems]
    held = sum(1 for path in graph.paths for n in kdl.fenced(path.read_text(encoding="utf-8")))
    drawn = [d for d in graph.defs.values() if d["kind"] != "template"]
    if held != len(drawn):
        problems.append(f"patterns.html: {held} schema definitions, {len(drawn)} in the explorer")
    templates = len(tp.load_all())
    if templates != len(graph.defs) - len(drawn):
        problems.append(f"patterns.html: {templates} templates, {len(graph.defs) - len(drawn)} in the explorer")
    problems += [f"{path.relative_to(ROOT)}: no page {page}" for page, _, path in playbook_pages()
                 if not (out_dir / page).exists()]
    problems += [f"no page {page}" for page, _ in REFEREE_PAGES if not (out_dir / page).exists()]
    done = [code for code in setting.region_order if (ROOT / "setting" / "region" / f"{code}.md").exists()]     # a region still being written owes these pages nothing
    if done and done == setting.region_order:
        problems += [f"hirelings.html: no {k} to hire with" for k, held in hire_data(setting).items() if not held]
    passing = json.loads((out_dir / "time.json").read_text(encoding="utf-8"))
    rolled = {code: r["rows"] for code, r in passing["regions"].items() if code in done}
    if (ROOT / "setting" / "Procedures.md").exists():       # the two the Playbook holds
        rolled |= {k: passing[k] for k in ("weather", "distance")}
    problems += [f"time.json: {k}'s table does not run 1 to 6" for k, rows in rolled.items() if sorted(rows) != list("123456")]
    for code in done:
        table = out_dir / table_file(code)
        problems += [f"{table_file(code)}: {p}" for p in
                     (tabletop.problems(setting.regions[code], json.loads(table.read_text(encoding="utf-8"))) if table.exists() else ["not built"])]
    for code in setting.region_order:
        for at, name in sc.inhabitants(code):
            box = f'id="who-{sc.slugify(at)}-{sc.slugify(name)}"'
            loc = setting.all_locations.get(at)
            pages = [f"region/{code}/index.html"] + ([f"region/{code}/{loc.num}.html"] if loc and name in dict(loc.features) else [])
            problems += [f"{page}: no box for {name}" for page in pages
                         if (out_dir / page).exists() and box not in (out_dir / page).read_text(encoding="utf-8")]
    cites = json.loads((out_dir / "cites.json").read_text(encoding="utf-8"))
    for t in setting.tables:
        held = cites["roll" if t.kind == "roll" else "entry"].get(t.name, {})
        for e in t.entries:
            if t.kind in ("roll", "entry") and (dict(e.fields).get("#") if t.kind == "roll" else e.title) not in held:
                problems.append(f"{t.name} / {e.title}: not in cites.json")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="_site", help="output directory (default: _site)")
    parser.add_argument("--patterns-only", action="store_true",
                        help="build only patterns.html - needs no setting/ content")
    parser.add_argument("--check", action="store_true",
                        help="fail if a table, field or page setting/ holds is not on the site")
    args = parser.parse_args()
    out_dir = (ROOT / args.out).resolve() if not os.path.isabs(args.out) else Path(args.out)
    if args.patterns_only:
        build_patterns_only(out_dir)
        print(f"Built patterns.html into {out_dir}")
        return 0
    setting = build(out_dir)
    page_count = sum(1 for _ in out_dir.rglob("*.html"))
    print(f"Built {page_count} pages for '{setting.name}' into {out_dir}")
    if args.check:
        problems = check(setting, out_dir)
        for p in problems:
            print(f"site: {p}")
        print(f"{len(problems)} problem(s)")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
