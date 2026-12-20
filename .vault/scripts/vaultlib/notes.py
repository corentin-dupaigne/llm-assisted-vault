"""Reading notes, titles and filenames, frontmatter, wikilinks, formatting."""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

import mdformat
import yaml

from .schema import DATE_FROM_FIELD, MANDATORY_FIELDS


def read_note(path: Path) -> str:
    """Read a note normalised to LF line endings, without a UTF-8 BOM.

    Notes written on Windows or by some mobile editors use CRLF; the frontmatter
    regex only matches ``---\\n``, so an un-normalised note would get a second
    frontmatter block stacked on top and its own turned into body text.
    """
    text = path.read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def title_from_stem(stem: str) -> str:
    """A filed note's title is its filename stem — the human-readable name the
    user gave the capture. Used verbatim (only trimmed) so acronyms and casing
    are preserved (``ArgoCD``, ``CRDs``, ``PV, PVC``). The note body — including
    any heading — is never inspected; titles come from the filename alone."""
    return stem.strip()

# Characters forbidden in (or hostile to) a note filename: the OS/Obsidian-illegal
# set plus the wikilink-significant `# ^ [ ]` and the alias pipe `|`.
_FILENAME_FORBIDDEN_RE = re.compile(r'[:?*"<>|#^\[\]]')

_FILENAME_SLASH_RE = re.compile(r"[\\/]+")

_FILENAME_WS_RE = re.compile(r"\s+")


def title_to_filename(title: str) -> str:
    """Turn a note's human title into a readable, Obsidian-safe filename.

    Deliberately *not* slugging: spaces and case are preserved so the filename
    reads as the title (``ArgoCD Helm Install No CRDs.md``) and resolves as a
    bare ``[[wikilink]]``. Only the characters that are illegal in a filename or
    that break wikilinks are removed/replaced — the minimal cleanup Obsidian
    itself does (``TCP/IP`` -> ``TCP-IP``, ``What is REST?`` -> ``What is REST``).
    """
    name = _FILENAME_SLASH_RE.sub("-", title)
    name = _FILENAME_FORBIDDEN_RE.sub("", name)
    name = _FILENAME_WS_RE.sub(" ", name).strip(" .")
    return f"{name or 'untitled'}.md"

# A leading YAML frontmatter block, and a `key:` line within one.
_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n?", re.DOTALL)

_FM_KEY_RE = re.compile(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$")

_FM_LIST_ITEM_RE = re.compile(r"^\s*-\s+(.*)$")


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Split a leading YAML frontmatter block from the body.

    Returns ``(inner, body)`` where ``inner`` is the block's content *without*
    the ``---`` delimiters (``None`` when the note has no frontmatter) and
    ``body`` is everything after it.
    """
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return None, text
    return match.group(1), text[match.end():]


def _plain_value(value):
    """Map a YAML-loaded value onto the JSON-friendly shapes the index stores:
    dates become ISO strings, list items and other scalars become strings."""
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, list):
        return [_plain_value(v) for v in value if v is not None]
    if isinstance(value, dict):
        return value
    return str(value)


def parse_frontmatter(inner: str) -> tuple[list[str], dict]:
    """Parse a frontmatter block into ``(ordered_keys, values)``.

    Uses a real YAML parser so quoted values (``domain: "go"``), nested and
    multi-line values read correctly. Falls back to a lenient line parser when
    the block is not valid YAML (hand-written notes often are not). Used only to
    read existing values; the original lines are preserved verbatim when
    re-emitting.
    """
    try:
        data = yaml.safe_load(inner)
    except yaml.YAMLError:
        data = None
    if isinstance(data, dict):
        keys = [str(k) for k in data]
        return keys, {str(k): _plain_value(v) for k, v in data.items()}
    return _parse_frontmatter_lenient(inner)


def _unquote(raw: str) -> str:
    """Strip whitespace and one pair of matching surrounding quotes."""
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def _parse_frontmatter_lenient(inner: str) -> tuple[list[str], dict]:
    """Line-based fallback for frontmatter that is not valid YAML.

    Supports the scalar, flow-list (`[a, b]`) and block-list (`- a`) forms that
    appear in hand-written and templated notes.
    """
    keys: list[str] = []
    values: dict = {}
    lines = inner.splitlines()
    i = 0
    while i < len(lines):
        match = _FM_KEY_RE.match(lines[i])
        if not match:
            i += 1
            continue
        key, raw = match.group(1), match.group(2).strip()
        keys.append(key)
        if raw == "":
            items, j = [], i + 1
            while j < len(lines) and (item := _FM_LIST_ITEM_RE.match(lines[j])):
                items.append(_unquote(item.group(1)))
                j += 1
            if items:
                values[key] = items
                i = j
                continue
            values[key] = None
        elif raw.startswith("[") and raw.endswith("]"):
            body = raw[1:-1].strip()
            values[key] = [_unquote(t) for t in body.split(",") if t.strip()] if body else []
        elif raw in ("null", "~"):
            values[key] = None
        else:
            values[key] = _unquote(raw)
        i += 1
    return keys, values


def render_field(key: str, value) -> str:
    """Render one mandatory field as a frontmatter line."""
    if key == "tags":
        return f"tags: [{', '.join(value or [])}]"
    if key == "project":
        return f"project: {value if value else 'null'}"
    return f"{key}: {value}"


def merge_frontmatter(original: str, *, domain: str, tags: list[str], date: str,
                      para: str, project: str | None,
                      area: str | None = None) -> tuple[str, str, dict]:
    """Merge the mandatory metadata into a note's existing frontmatter.

    Captured notes may already carry frontmatter (e.g. Obsidian/Dataview
    templates). Existing fields — mandatory or not — are kept **verbatim** and
    never overridden; only the mandatory fields that are *missing* are appended,
    so the result is always a single frontmatter block. ``area`` is not
    mandatory: it is only added for a note filed into an area subfolder. Returns
    ``(frontmatter, body, effective)`` where ``effective`` holds the
    authoritative mandatory values (existing wins) for the index.
    """
    inner, body = split_frontmatter(original)

    if inner:
        existing_keys, existing_values = parse_frontmatter(inner)
        lines = [inner]
    else:
        existing_keys, existing_values = [], {}
        lines = []
    # One date: a note that brings its own creation date keeps it as `date`.
    date = str(existing_values.get(DATE_FROM_FIELD) or date)
    computed = {"domain": domain, "tags": tags, "date": date,
                "para": para, "project": project}

    for key in MANDATORY_FIELDS:
        if key not in existing_keys:
            lines.append(render_field(key, computed[key]))
    if area and "area" not in existing_keys:
        lines.append(f"area: {area}")

    frontmatter = "---\n" + "\n".join(lines) + "\n---\n"

    effective = {
        key: existing_values[key] if key in existing_keys else computed[key]
        for key in MANDATORY_FIELDS
    }
    effective["area"] = existing_values.get("area") or area
    return frontmatter, body, effective


def resolve_wikilinks(raw_links: list[str], index: dict) -> list[str]:
    """Validate the model's wikilinks against the index, as bare ``[[Title]]``.

    Filenames are the readable title now, so Obsidian resolves a link by its
    basename directly — the model is asked to build each link from the target
    note's title (``[[ArgoCD Helm Install No CRDs]]``). This is a safety net over
    that contract: each link is matched against the indexed notes by title *or*
    basename and re-emitted as the canonical basename, so it always resolves. A
    link matching no indexed note (a hallucinated target) is dropped rather than
    written broken — that is what would otherwise spawn a stray note.
    """
    by_title: dict[str, str] = {}   # title -> file basename
    by_stem: set[str] = set()       # known file basenames
    for note in index.get("notes", []):
        path = note.get("path")
        if not path:
            continue
        basename = Path(path).stem
        by_stem.add(basename)
        if note.get("title"):
            by_title[note["title"]] = basename

    resolved: list[str] = []
    seen: set[str] = set()
    for raw in raw_links:
        # Accept whatever the model emitted ([[Title]], [[Title|alias]], a name
        # with .md, or a path) and reduce it to the target text to match on.
        target = raw.strip().strip("[]").split("|", 1)[0].strip()
        if target.endswith(".md"):
            target = target[:-3]
        stem = by_title.get(target)
        if stem is None:
            cand = target.rsplit("/", 1)[-1]  # last path component, if any
            stem = cand if cand in by_stem else (target if target in by_stem else None)
        if stem and stem not in seen:
            resolved.append(f"[[{stem}]]")
            seen.add(stem)
    return resolved


def build_links_section(wikilinks: list[str]) -> str:
    lines = "\n".join(f"- {link}" for link in wikilinks)
    return f"\n## Links\n\n{lines}\n"


def format_markdown(text: str) -> str:
    """Normalize the Markdown body's formatting before it is filed.

    The `wikilink` extension keeps `[[Obsidian links]]` intact (mdformat would
    otherwise escape the brackets). The YAML frontmatter is deliberately *not*
    passed through here — it is built canonically and reattached verbatim, so
    the formatter never rewrites `project: null` or reorders keys.
    """
    return mdformat.text(text, extensions={"wikilink"})
