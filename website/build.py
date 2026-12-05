#!/usr/bin/env python3
"""Render the Gripsack site into public/: static HTML and one stylesheet.

The only script is THEME, a few inline lines for the light/dark/system switch;
without JavaScript the switch is hidden and the pages follow the system setting.

    uv run --with markdown --with pygments python website/build.py --core ../gripsack --core-ref core-v0.63.0
    python3 -m http.server 8000 --directory public
    python3 website/publish.py

The pages describe Gripsack DOCUMENTS (below). install.sh and the released
version come from the named commit of a local core clone, so the served
installer is a released one. While that release is older than DOCUMENTS the
site says so on every page and in its install sections; build from the
core-v1.0.0 tag and those notices disappear.

Where things live:
  pages/index.html   landing page body
  pages/*.md         start, reference, outside, candidate, 404
  examples/          every TOML example and companion file shown on the site
  assets/            site.css, icon.svg (favicon, and inlined as the header mark so it
                     takes the theme's colours), og.png (rendered from og.svg)

Pages never contain TOML. They cut it from examples/ with a directive on its
own line, so syntax is corrected in one place:
  {{toml dotfiles/gripsack.toml}}                     the whole file
  {{toml dotfiles/gripsack.toml: tools, env}}
        named tables in the order listed; `top` is the text before the first
        table and #n the nth entry of an array of tables
  {{file outside/hooks/enable-timers.sh}}             any other example file
examples/ holds one directory per workspace (dotfiles/ is the home of the
walkthrough, machines/ the same home on several machines, project/ its
repository). A block is captioned with the file's path inside its workspace;
a TOML file not called gripsack.toml is a fragment of one and is captioned
gripsack.toml. A .sh file directly in examples/ is a command listing and has
no caption. A file under home/ or home.NAME/ is a dotfile, shown with
{{file ...}}; if it is TOML it belongs to another program and may have any tables.
Other substitutions: {{version}}, {{released}}, {{repo}}, {{wiki}}, {{tracking}}
(the 1.0 tracking issue), {{rfc}} (the 1.0 RFC), and the blocks {{#development}}...{{/development}} and {{#released}}...{{/released}}.
Fenced code in Markdown must name its language; Pygments highlights it at
build time. Terminal sessions are ```console blocks. Long-tail material
(changelog, FAQ, the guides to several machines and to validating configuration,
operations, guarantees, design history) is on the GitHub wiki.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "public"
EXAMPLES = SRC / "examples"
DOCUMENTS = "1.0"
SITE = "https://gripsack.dev"
REPO = "https://github.com/gripsack-dev/gripsack"
WIKI = f"{REPO}/wiki"
TAGLINE = "your tools, environments and dotfiles in one TOML file"
DESCRIPTION = ("One line per tool in gripsack.toml, every byte pinned in gripsack.lock. In a repository, "
               "grip shell opens a shell with the project's tools. In your dotfiles, grip apply deploys "
               "tools and files to your home directory, with generations and rollback. Linux and WSL2.")
TRACKING = f"{REPO}/issues/470"

# slug -> (source, navigation label). The first four are the whole site; candidate.md is the
# page of the release candidate, while 1.0.0 is not released.
PAGES = {
    "index": ("pages/index.html", ""),
    "start": ("pages/start.md", "Get started"),
    "reference": ("pages/reference.md", "Reference"),
    "outside": ("pages/outside.md", "Outside Gripsack"),
    "candidate": ("pages/candidate.md", "Try 1.0 rc.1"),
    "404": ("pages/404.md", ""),
}
LANGUAGES = {".toml": "toml", ".lock": "toml", ".sh": "bash", ".bash": "bash", ".bashrc": "bash",
             ".yaml": "yaml", ".service": "systemd", ".timer": "systemd", ".py": "python", "justfile": "make"}
# The top-level names of gripsack.toml and gripsack.lock in 1.0; anything else in an example is a mistake.
TABLES = {".toml": {"tools", "env", "environments", "files", "hooks", "home", "mirrors", "defaults"},
          ".lock": {"version", "tool"}}
# Where the walkthrough keeps each example workspace; shown in front of its files' captions.
WORKSPACES = {"dotfiles": "~/dotfiles/", "machines": "~/dotfiles/", "project": "~/src/api/"}

ICON = (SRC / "assets" / "icon.svg").read_text()
# The header carries icon.svg inline, so site.css can colour it from the active theme.
MARK = re.sub(r">\s+<", "><", re.sub(r"<!--.*?-->", "", ICON, flags=re.S)).strip().replace(
    "<svg ", '<svg class="mark" width="32" height="32" aria-hidden="true" ', 1)

# Inline in <head> so a stored choice applies before first paint. "system" stores nothing.
THEME = """<script>
(function (d, root) {
  function show(theme) {
    root.dataset.theme = theme;
    d.querySelectorAll("[data-theme-set]").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.themeSet === theme); });
  }
  var stored; try { stored = localStorage.getItem("theme"); } catch (e) {}
  show(stored === "light" || stored === "dark" ? stored : "system");
  d.addEventListener("DOMContentLoaded", function () { show(root.dataset.theme); });
  d.addEventListener("click", function (event) {
    var button = event.target.closest("[data-theme-set]");
    if (!button) return;
    var theme = button.dataset.themeSet;
    show(theme);
    try { theme === "system" ? localStorage.removeItem("theme") : localStorage.setItem("theme", theme); } catch (e) {}
  });
})(document, document.documentElement);
</script>"""
THEMES = {  # 16x16 line icons; site.css sets the stroke
    "light": '<circle cx="8" cy="8" r="2.75"/><path d="M8 1.5v1.25M8 13.25v1.25M1.5 8h1.25M13.25 8h1.25'
             'M3.4 3.4l.9.9M11.7 11.7l.9.9M3.4 12.6l.9-.9M11.7 4.3l.9-.9"/>',
    "dark": '<path d="M13.5 9.6A5.75 5.75 0 0 1 6.4 2.5a5.75 5.75 0 1 0 7.1 7.1z"/>',
    "system": '<rect x="2" y="3" width="12" height="8" rx="1.5"/><path d="M6 13.5h4M8 11v2.5"/>',
}

# --- code blocks -----------------------------------------------------------

DIRECTIVE = re.compile(r"^\{\{(toml|file) ([\w./-]+)(?:: ([^}]+))?\}\}$", re.M)
FENCE = re.compile(r'<pre><code class="language-(\w+)">(.*?)</code></pre>', re.S)
VERB = re.compile(r'(<span class="go"> {2,})([A-Z][a-z]+)(?= )')  # "     Locked ripgrep ..."


def code_block(text: str, language: str, title: str = "") -> str:
    body = highlight(text.strip("\n"), get_lexer_by_name(language), HtmlFormatter(nowrap=True)).rstrip("\n")
    if language == "console":  # the right-aligned status word that starts a line of grip's output
        body = VERB.sub(r"\1<b>\2</b>", body)
    caption = f"<figcaption>{html.escape(title)}</figcaption>" if title else ""
    label = html.escape(title or {"bash": "Commands", "sh": "Commands", "console": "Terminal session"}
                        .get(language, "Example"))
    return (f'<figure class="code">{caption}<pre tabindex="0" role="region" aria-label="{label}">'
            f'<code class="language-{language}">{body}</code></pre></figure>')


def toml_tables(text: str) -> list[tuple[str, str]]:
    """Split a TOML file into (table name, text); comments directly above a table stay with it."""
    blocks: list[tuple[str, list[str]]] = [("top", [])]
    pending: list[str] = []
    for line in text.split("\n"):
        header = re.match(r"\[\[?([^\]]+)\]\]?\s*(?:#.*)?$", line)
        if header:
            blocks.append((header.group(1), [*pending, line]))
            pending = []
        elif line.startswith("#") or not line.strip():
            pending.append(line)
        else:
            blocks[-1][1].extend([*pending, line])
            pending = []
    return [(name, "\n".join(lines).strip("\n")) for name, lines in blocks]


def dotfile(path: Path) -> bool:
    """Is this example a file under a workspace's home/ or home.NAME/?"""
    return any(part.split(".")[0] == "home" for part in path.relative_to(EXAMPLES).parts[:-1])


def caption(path: Path) -> str:
    workspace, *inner = path.relative_to(EXAMPLES).parts
    if not inner:  # directly in examples/
        return "gripsack.toml" if path.suffix == ".toml" else "" if path.suffix == ".sh" else path.name
    if path.suffix == ".toml" and path.name != "gripsack.toml" and not dotfile(path):  # a fragment of a gripsack.toml
        return "gripsack.toml"
    return WORKSPACES.get(workspace, "") + "/".join(inner)


def example(match: re.Match) -> str:
    kind, name, selection = match.groups()
    path = EXAMPLES / name
    title = caption(path)
    if kind == "file":
        return code_block(path.read_text(), LANGUAGES[path.suffix or path.name], title)
    if selection is None:
        return code_block(path.read_text(), "toml", title)
    tables = toml_tables(path.read_text())
    chosen = []
    for wanted in (item.strip() for item in selection.split(",")):
        table, _, nth = wanted.partition("#")
        found = [body for label, body in tables if label == table]
        assert found, f"{name}: no table [{table}]"
        chosen.append(found[int(nth) - 1] if nth else "\n\n".join(found))
    return code_block("\n\n".join(chosen), "toml", title)


def render_markdown(text: str) -> str:
    assert "```toml" not in text, "TOML belongs in website/examples/; use a {{toml ...}} directive"
    blocks: list[str] = []

    def stash(match: re.Match) -> str:
        blocks.append(example(match))
        return f"\n\nCODEBLOCK{len(blocks) - 1}END\n\n"

    body = markdown.markdown(DIRECTIVE.sub(stash, text),
                             extensions=["fenced_code", "tables", "toc", "sane_lists"])
    assert "<pre><code>" not in body, "a fenced code block has no language label"
    body = FENCE.sub(lambda m: code_block(html.unescape(m.group(2)), m.group(1)), body)
    body = re.sub(r"<p>CODEBLOCK(\d+)END</p>", lambda m: blocks[int(m.group(1))], body)
    return body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")


# --- pages -----------------------------------------------------------------

def layout(slug: str, title: str, body: str, toc: list[tuple[str, str]], released: str, css: str) -> str:
    path = "" if slug == "index" else f"{slug}.html"
    development = not released.startswith(DOCUMENTS + ".")
    nav = "".join(
        f'<a href="/{page}.html"{" aria-current=page" if page == slug else ""}>{label}</a>'
        for page, (_, label) in PAGES.items() if label)
    notice = (f'<p class="notice"><strong>Gripsack {DOCUMENTS} is in development.</strong> These pages '
              f"describe it. The current release is {released}, which does not read "
              f'<code>gripsack.toml</code> yet. <a href="/candidate.html">Try the release candidate</a> · '
              f'<a href="{TRACKING}">Follow the work</a></p>'
              if development else "")
    if slug == "index":
        main = f'<main id="main" class="home">\n{body}\n</main>'
    else:
        links = "".join(f'<li><a href="#{anchor}">{label}</a></li>' for anchor, label in toc)
        aside = f'<nav class="toc" aria-label="On this page"><p>On this page</p><ul>{links}</ul></nav>'
        main = f'<div class="doc">\n{aside if toc else ""}\n<main id="main" class="prose">\n{body}\n</main>\n</div>'
    switch = "".join(
        f'<button type="button" data-theme-set="{name}" aria-pressed="false" aria-label="{name.title()} theme" '
        f'title="{name.title()} theme"><svg viewBox="0 0 16 16" aria-hidden="true">{icon}</svg></button>'
        for name, icon in THEMES.items())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{DESCRIPTION}">
<meta name="color-scheme" content="light dark">
<meta property="og:title" content="{title}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/{path}">
<meta property="og:site_name" content="Gripsack">
<meta property="og:description" content="{DESCRIPTION}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="627">
<meta property="og:image:alt" content="Gripsack: {TAGLINE}.">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{SITE}/{path}">
<link rel="icon" href="/assets/icon.svg?v={hashlib.sha1(ICON.encode()).hexdigest()[:8]}" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css?v={css}">
{THEME}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <a class="brand" href="/">{MARK}<span>gripsack</span></a>
  <nav aria-label="Site">{nav}<a href="{WIKI}">Wiki</a><a href="{REPO}">GitHub</a></nav>
  <div class="theme" role="group" aria-label="Theme">{switch}</div>
</header>
{notice}
{main}
<footer class="foot">
  <nav aria-label="On the wiki">
    <span>On the wiki</span>
    <a href="{WIKI}/Changelog">Changelog</a>
    <a href="{WIKI}/FAQ">FAQ</a>
    <a href="{WIKI}/Multiple-machines">Multiple machines</a>
    <a href="{WIKI}/Validating-configs">Validating configs</a>
    <a href="{WIKI}/Migrating-to-1.0">Coming from 0.6x</a>
    <a href="{WIKI}/Operations">Operations</a>
    <a href="{WIKI}/Guarantees">Guarantees</a>
    <a href="{WIKI}/Design-history">Design history</a>
  </nav>
  <p>Gripsack {DOCUMENTS}{" (in development)" if development else ""} · MIT · <a href="{REPO}">gripsack-dev/gripsack</a> · © 2026 <a href="https://github.com/tknawara">Tarek Nawara</a></p>
</footer>
</body>
</html>
"""


def build(released: str, installer: bytes) -> None:
    # Every example must at least parse and use only the tables of the 1.0 format.
    # A dotfile under home/ or home.NAME/ is another program's and only has to parse.
    for path in sorted([*EXAMPLES.rglob("*.toml"), *EXAMPLES.rglob("*.lock")]):
        tables = set(tomllib.loads(path.read_text()))
        if dotfile(path):
            continue
        unknown = tables - TABLES[path.suffix]
        assert not unknown, f"{path}: not a table of the 1.0 format: {sorted(unknown)}"
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets", ignore=shutil.ignore_patterns("og.svg"))
    css = hashlib.sha1((SRC / "assets" / "site.css").read_bytes()).hexdigest()[:8]
    development = not released.startswith(DOCUMENTS + ".")
    keep, drop = ("development", "released") if development else ("released", "development")
    values = {"version": f"{DOCUMENTS} (in development)" if development else released,
              "released": released, "repo": REPO, "wiki": WIKI, "tracking": TRACKING, "rfc": f"{REPO}/pull/491"}
    for slug, (source, _) in PAGES.items():
        text = (SRC / source).read_text()
        text = re.sub(rf"\{{\{{#{drop}\}}\}}.*?\{{\{{/{drop}\}}\}}\n?", "", text, flags=re.S)
        text = re.sub(rf"\{{\{{[#/]{keep}\}}\}}\n?", "", text)
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        if source.endswith(".md"):
            body = render_markdown(text)
            heading = re.search(r"<h1[^>]*>(.*?)</h1>", body).group(1)
            title = re.sub(r"<[^>]+>", "", heading) + " · Gripsack"
        else:
            body, title = DIRECTIVE.sub(example, text), f"Gripsack: {TAGLINE}"
        unresolved = re.search(r"\{\{[#/]?[a-z]+[^}]*\}\}", body)
        assert not unresolved, f"{source}: unresolved {unresolved.group()}"
        toc = [(anchor, re.sub(r"<[^>]+>", "", inner))
               for anchor, inner in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)]
        (OUT / f"{slug}.html").write_text(layout(slug, title, body, toc, released, css))
        print(f"built {slug}.html")
    (OUT / "CNAME").write_text("gripsack.dev\n")  # GitHub Pages reads the custom domain from here
    (OUT / "install.sh").write_bytes(installer)


def core_inputs(core: Path, reference: str) -> tuple[str, bytes]:
    def git(*arguments: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(core), *arguments])

    commit = git("rev-parse", "--verify", "--end-of-options", reference + "^{commit}").decode().strip()
    manifest = tomllib.loads(git("show", f"{commit}:Cargo.toml").decode())
    return manifest["workspace"]["package"]["version"], git("show", f"{commit}:install.sh")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--core", type=Path, required=True, help="local clone of gripsack-dev/gripsack")
    parser.add_argument("--core-ref", default="HEAD", help="released core commit or tag")
    arguments = parser.parse_args()
    version, script = core_inputs(arguments.core.resolve(), arguments.core_ref)  # before touching public/
    build(version, script)
    print(f"site for Gripsack {DOCUMENTS}; installer and release from core {version}")
