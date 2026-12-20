"""``vault.index.json``, the unfileable state, and reconciliation of both
with the notes on disk."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import paths
from .gitops import touch
from .notes import (
    _FM_KEY_RE,
    parse_frontmatter,
    read_note,
    render_field,
    split_frontmatter,
    title_from_stem,
)
from .schema import ALLOWED_PARA_ROOTS, DATE_FROM_FIELD


def load_index() -> dict:
    with paths.INDEX_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def save_index(index: dict) -> None:
    touch(paths.INDEX_PATH)
    with paths.INDEX_PATH.open("w", encoding="utf-8") as fh:
        json.dump(index, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def load_unfileable_state() -> dict:
    """``{inbox filename: {"sha256", "reason", "date"}}`` for notes left in the
    Inbox by a previous run. Missing file means no state yet."""
    if not paths.UNFILEABLE_STATE_PATH.is_file():
        return {}
    with paths.UNFILEABLE_STATE_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def save_unfileable_state(state: dict) -> None:
    touch(paths.UNFILEABLE_STATE_PATH)
    with paths.UNFILEABLE_STATE_PATH.open("w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False, sort_keys=True)
        fh.write("\n")


def prune_unfileable_state() -> bool:
    """Drop state for notes that are gone (filed, renamed or deleted by hand).
    Keys are Inbox filenames, or repo-relative paths for notes enriched in
    place. Returns ``True`` if the state file changed."""
    state = load_unfileable_state()
    kept = {name: entry for name, entry in state.items()
            if (paths.INBOX_DIR / name).is_file() or (paths.REPO_ROOT / name).is_file()}
    if kept == state:
        return False
    save_unfileable_state(kept)
    return True


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def detect_folders(root: Path) -> list[str]:
    """Immediate subfolders of ``root``, sorted for a stable, diff-friendly index.

    One subfolder per active project (``Projects/``) or area of responsibility
    (``Areas/``) is the on-disk convention (see CLAUDE.md), so the folder listing
    is the source of truth.
    """
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if p.is_dir())


def detect_projects() -> list[str]:
    """Active project names = the immediate subfolders of ``Projects/``."""
    return detect_folders(paths.PROJECTS_DIR)


def detect_areas() -> list[str]:
    """Area names = the immediate subfolders of ``Areas/``."""
    return detect_folders(paths.AREAS_DIR)


def sync_projects(index: dict) -> bool:
    """Refresh ``index['projects']`` and ``index['areas']`` from the folders.

    Returns ``True`` if the index changed, so the caller can decide whether to
    persist it. The folder listing is authoritative: entries whose folder no
    longer exists are dropped, newly created folders are added. ``areas`` is only
    written once an area folder exists, so a vault without areas keeps its index.
    """
    changed = False
    detected = detect_projects()
    if index.get("projects") != detected:
        index["projects"] = detected
        changed = True
    areas = detect_areas()
    if areas != (index.get("areas") or []):
        index["areas"] = areas
        changed = True
    return changed


def scan_filed_notes() -> dict[str, Path]:
    """Map every filed note's repo-relative path to its file, across PARA roots.

    Walks the four PARA roots recursively (only ``Projects/`` nests, one level
    deep). ``Atlas/``, ``Templates/``, ``Attachments/`` and ``Inbox/`` are
    deliberately not scanned — they are never part of the index.
    """
    found: dict[str, Path] = {}
    for root in sorted(ALLOWED_PARA_ROOTS):
        base = paths.REPO_ROOT / root
        if not base.is_dir():
            continue
        for path in base.rglob("*.md"):
            if path.is_file():
                found[path.relative_to(paths.REPO_ROOT).as_posix()] = path
    return found


def placement_of(rel_path: str) -> tuple[str, str | None, str | None]:
    """``(para, project, area)`` implied by a note's repo-relative location."""
    parts = Path(rel_path).parts
    para = parts[0]
    project = parts[1] if para == "Projects" and len(parts) > 2 else None
    area = parts[1] if para == "Areas" and len(parts) > 2 else None
    return para, project, area


def entry_from_file(rel_path: str, path: Path, existing: dict | None) -> dict:
    """Build an index entry from a filed note's current on-disk state.

    ``para``/``project`` are derived from the file's *location* (authoritative
    for where the note physically lives, so a hand-moved note self-corrects);
    ``domain``/``tags``/``date`` are read from its frontmatter and ``title`` is
    its filename. A missing ``date`` falls back to the note's existing index
    entry, so a hand-written note without one does not churn the index.
    """
    text = read_note(path)
    inner, _ = split_frontmatter(text)
    values = parse_frontmatter(inner)[1] if inner else {}

    para, project, area = placement_of(rel_path)

    tags = values.get("tags")
    if not isinstance(tags, list):
        tags = [tags] if tags else []

    entry = {
        "title": title_from_stem(path.stem),
        "path": rel_path,
        "domain": values.get("domain"),
        "tags": tags,
        "para": para,
        "project": project,
        "date": (values.get("date") or values.get(DATE_FROM_FIELD)
                 or (existing or {}).get("date")),
    }
    if area:  # only for notes in an area subfolder, so older entries don't churn
        entry["area"] = area
    return entry

_PLACEMENT_KEYS = ("para", "project", "area")


def sync_placement_frontmatter(rel_path: str, path: Path) -> dict | None:
    """Make a filed note's ``para``/``project``/``area`` match its folder.

    The folder is authoritative (the index already follows it), so a note moved
    by hand would otherwise keep stale placement fields. Only notes whose
    frontmatter already carries ``para`` are concerned, and ``llm: skip`` opts
    out. Exactly those three lines change, in place; every other line and the
    body are left byte-for-byte. ``project`` is always kept (``null`` outside
    ``Projects/``), while ``area`` exists only in an area subfolder, as for a
    newly filed note. Returns the outcome, or ``None`` when nothing changed.
    """
    text = read_note(path)
    inner, body = split_frontmatter(text)
    if inner is None:
        return None
    values = parse_frontmatter(inner)[1]
    if "para" not in values or str(values.get("llm") or "").lower() == "skip":
        return None

    para, project, area = placement_of(rel_path)
    want = {"para": para, "project": project, "area": area}
    if all((values.get(k) or None) == want[k] for k in _PLACEMENT_KEYS):
        return None

    lines: list[str] = []
    for line in inner.split("\n"):
        match = _FM_KEY_RE.match(line)
        key = match.group(1) if match else None
        if key == "area":
            continue  # re-added below when the folder calls for one
        if key in ("para", "project"):
            line = render_field(key, want[key])
        lines.append(line)
    if "project" not in values:
        lines.append(render_field("project", project))
    if area:
        lines.append(f"area: {area}")

    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + body, encoding="utf-8")
    touch(path)
    print(f"  ✓ Synced {rel_path} frontmatter with its folder")
    return {"status": "synced", "filename": rel_path}


def sync_all_placement_frontmatter() -> list[dict]:
    """Run ``sync_placement_frontmatter`` over every filed note (no API call)."""
    outcomes = []
    for rel, path in sorted(scan_filed_notes().items()):
        outcome = sync_placement_frontmatter(rel, path)
        if outcome:
            outcomes.append(outcome)
    return outcomes


def collect_canonical(existing: list[str], in_use: list[str]) -> list[str]:
    """Canonical list of the values actually in use, stable for diffs.

    Keeps the existing entries that are still in use in their current order (so
    the file does not churn), then appends any newly seen values in order of
    first appearance. Values no note uses any more are dropped — the list is
    defined as the domains/tags currently *in use*.
    """
    in_use_set = set(in_use)
    result: list[str] = []
    seen: set[str] = set()
    for value in [*existing, *in_use]:
        if value in in_use_set and value not in seen:
            result.append(value)
            seen.add(value)
    return result


def reconcile_index(index: dict) -> bool:
    """Re-derive the index entries from the vault's filed notes on disk.

    The index is the LLM's only source of truth, but a user may edit a filed
    note's frontmatter or rename its title by hand — and the filing pipeline,
    which only ever writes the *new* note it just filed, would never propagate
    those edits. This refreshes every indexed note from its file, drops entries
    whose file is gone, adds notes that appeared on disk, and recomputes the
    ``domains``/``tags`` canonical lists from actual usage. Returns ``True`` if
    anything changed, so the caller can persist and commit the correction.
    """
    on_disk = scan_filed_notes()
    old_notes = index.get("notes", [])

    notes: list[dict] = []
    seen: set[str] = set()
    # Refresh notes already in the index in their current order (diff-friendly);
    # drop any whose file no longer exists.
    for note in old_notes:
        rel = note.get("path")
        if rel in on_disk and rel not in seen:
            notes.append(entry_from_file(rel, on_disk[rel], note))
            seen.add(rel)
    # Append notes present on disk but never indexed (created or moved in by
    # hand), sorted for a stable order.
    for rel in sorted(on_disk):
        if rel not in seen:
            notes.append(entry_from_file(rel, on_disk[rel], None))
            seen.add(rel)

    domains = collect_canonical(index.get("domains", []),
                                [n["domain"] for n in notes if n["domain"]])
    tags = collect_canonical(index.get("tags", []),
                             [t for n in notes for t in n["tags"]])

    if (notes == old_notes and domains == index.get("domains", [])
            and tags == index.get("tags", [])):
        return False

    index["notes"], index["domains"], index["tags"] = notes, domains, tags
    return True
