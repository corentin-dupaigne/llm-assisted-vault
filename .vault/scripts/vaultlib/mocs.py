"""Automatic Maps of Content in ``Atlas/``."""

from __future__ import annotations

import os
import re
from collections import Counter

from . import paths
from .gitops import touch
from .notes import parse_frontmatter, read_note, split_frontmatter, title_to_filename

# A domain with at least this many notes and no MOC in Atlas/ gets one.
MOC_MIN_NOTES = int(os.environ.get("VAULT_MOC_MIN_NOTES") or 5)

TEMPLATER_BLOCK_RE = re.compile(r"<%\*.*?%>\n?", re.DOTALL)

DEFAULT_MOC = """---
type: moc
theme: {theme}
created: {created}
---
# {title} — Map of Content

## Primary notes

```dataview
LIST
FROM "Projects" OR "Areas" OR "Resources" OR "Archive"
WHERE domain = this.theme
SORT date DESC
```

## Related notes

```dataview
LIST
FROM "Projects" OR "Areas" OR "Resources" OR "Archive"
WHERE contains(tags, this.theme) AND domain != this.theme
SORT date DESC
```
"""


def moc_title(domain: str) -> str:
    return " ".join(word.capitalize() for word in domain.split("-"))


def render_moc(domain: str, created: str) -> str:
    """The MOC for ``domain``, rendered from the user's ``Templates/moc.md``.

    Both template syntaxes are filled in: Templater (``<% title %>``,
    ``<% theme %>``, ``<% tp.date.now("YYYY-MM-DD") %>``, with its prompt block
    dropped) and Obsidian core templates (``{{title}}``, ``{{date}}``). The
    frontmatter ``theme:`` is always set to the domain. Editing the template
    therefore changes every future MOC. Falls back to a built-in layout when the
    template is missing or still has unknown placeholders.
    """
    title = moc_title(domain)
    if paths.MOC_TEMPLATE_PATH.is_file():
        text = TEMPLATER_BLOCK_RE.sub("", read_note(paths.MOC_TEMPLATE_PATH))
        for placeholder, value in (("<% title %>", title), ("<% theme %>", domain),
                                   ('<% tp.date.now("YYYY-MM-DD") %>', created),
                                   ("{{title}}", title), ("{{date}}", created)):
            text = text.replace(placeholder, value)
        inner, body = split_frontmatter(text)
        if inner is not None:
            lines = [line for line in inner.splitlines() if not line.startswith("theme:")]
            text = "---\n" + "\n".join([*lines[:1], f"theme: {domain}", *lines[1:]]) \
                + "\n---\n" + body
        if "<%" not in text and "{{" not in text:
            return text
    return DEFAULT_MOC.format(theme=domain, title=title, created=created)


def existing_moc_themes() -> set[str]:
    themes: set[str] = set()
    if paths.ATLAS_DIR.is_dir():
        for path in paths.ATLAS_DIR.glob("*.md"):
            inner, _ = split_frontmatter(read_note(path))
            theme = parse_frontmatter(inner)[1].get("theme") if inner else None
            if theme:
                themes.add(str(theme))
    return themes


def create_mocs(index: dict, created: str) -> list[dict]:
    """Create a MOC in ``Atlas/`` for each domain with ``MOC_MIN_NOTES`` notes or
    more and no MOC yet (matched by the MOC's ``theme``). No API call.

    Only new files are created — an existing MOC is never modified — and every
    generated theme is remembered in ``index["generated_mocs"]``, so a MOC the
    user deletes is not recreated.
    """
    counts = Counter(n["domain"] for n in index.get("notes", []) if n.get("domain"))
    have = existing_moc_themes() | set(index.get("generated_mocs") or [])
    outcomes: list[dict] = []
    for domain, count in sorted(counts.items()):
        if count < MOC_MIN_NOTES or domain in have:
            continue
        path = paths.ATLAS_DIR / title_to_filename(f"{moc_title(domain)} MOC")
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_moc(domain, created), encoding="utf-8")
        touch(path)
        index.setdefault("generated_mocs", []).append(domain)
        rel = path.relative_to(paths.REPO_ROOT).as_posix()
        print(f"  ✓ Created MOC {rel} ({count} {domain} notes)")
        outcomes.append({"status": "moc", "filename": domain, "target_path": rel})
    return outcomes
