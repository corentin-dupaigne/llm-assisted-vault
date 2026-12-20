"""Enriching notes filed by hand, in place."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from anthropic import Anthropic, APIError

from . import paths
from .gitops import touch
from .index import (
    content_hash,
    load_index,
    load_unfileable_state,
    placement_of,
    reconcile_index,
    save_index,
    save_unfileable_state,
)
from .llm import classify_note
from .notes import (
    build_links_section,
    merge_frontmatter,
    parse_frontmatter,
    read_note,
    resolve_wikilinks,
    split_frontmatter,
)

# Notes placed directly in these folders (not via the Inbox) are enriched in
# place when they carry no `domain`. Archive is left alone: enriching inactive
# notes is not worth an API call.
ENRICH_ROOTS = ("Projects", "Areas", "Resources")

# Cap per run so a large backlog (e.g. an imported vault) is spread over pushes.
ENRICH_MAX_PER_RUN = int(os.environ.get("VAULT_ENRICH_MAX_PER_RUN") or 20)


def needs_enrichment(path: Path) -> bool:
    """A note the user put straight into a PARA folder and that was never
    processed: it has content but no ``domain``. Once enriched it has one, so it
    is never touched again. ``llm: skip`` in its frontmatter opts it out."""
    inner, body = split_frontmatter(read_note(path))
    values = parse_frontmatter(inner)[1] if inner else {}
    if values.get("domain") or not body.strip():
        return False
    return str(values.get("llm") or "").lower() != "skip"


def find_unenriched() -> list[Path]:
    """Notes needing enrichment across ``ENRICH_ROOTS``, in a stable order."""
    found: list[Path] = []
    for root in ENRICH_ROOTS:
        base = paths.REPO_ROOT / root
        if base.is_dir():
            found += [p for p in sorted(base.rglob("*.md"))
                      if p.is_file() and needs_enrichment(p)]
    return found

_LINKS_HEADING_RE = re.compile(r"^## Links\s*$", re.MULTILINE)


def apply_in_place(path: Path, decision: dict, index: dict,
                   processing_date: str) -> dict:
    """Add the missing metadata and links to a note filed by hand.

    The location is the user's decision: the note is never moved, and
    ``para``/``project``/``area`` come from its folder. Only missing frontmatter
    fields are added and a ``## Links`` section is appended (unless the note has
    one); the body is otherwise left byte-for-byte as written — no reformatting,
    since the user may still be editing it. If the model would have placed the
    note elsewhere, that is returned as a hint for the commit message only.
    """
    rel = path.relative_to(paths.REPO_ROOT).as_posix()
    domain = decision.get("domain")
    if not domain:
        return {"status": "unfileable", "filename": rel,
                "reason": "rejected: model omitted domain"}
    para, project, area = placement_of(rel)
    original = read_note(path)
    frontmatter, body, _ = merge_frontmatter(
        original, domain=domain, tags=decision.get("tags") or [],
        date=processing_date, para=para, project=project, area=area)

    links = [link for link in resolve_wikilinks(decision.get("wikilinks") or [], index)
             if link != f"[[{path.stem}]]"]
    if links and not _LINKS_HEADING_RE.search(body):
        body = body.rstrip("\n") + "\n" + build_links_section(links)
    path.write_text(frontmatter + body, encoding="utf-8")
    touch(path)

    outcome = {"status": "enriched", "filename": rel}
    model_place = (decision.get("para"), decision.get("project") or None,
                   decision.get("area") or None)
    if model_place[0] and model_place != (para, project, area):
        where = "/".join(part for part in model_place if part)
        outcome["hint"] = f"model would have filed it under {where}"
    print(f"  ✓ Enriched {rel} in place")
    return outcome


def process_in_place(client: Anthropic, system_prompt: str, note_paths: list[Path],
                     processing_date: str) -> list[dict]:
    """Enrich notes filed by hand (see ``apply_in_place``). Same cost guards as
    the Inbox: a note unchanged since it came back unfileable is skipped, and an
    API error is recorded without stopping the run. The index is refreshed from
    disk afterwards."""
    outcomes: list[dict] = []
    state = load_unfileable_state()
    state_before = dict(state)

    for path in note_paths:
        rel = path.relative_to(paths.REPO_ROOT).as_posix()
        print(f"- {rel} (in place)")
        content = read_note(path)
        digest = content_hash(content)
        if state.get(rel, {}).get("sha256") == digest:
            print("  · Skipped: unchanged since it was found unfileable.")
            continue

        index = load_index()
        try:
            decision = classify_note(client, system_prompt, content, index,
                                     location=rel)
        except APIError as exc:
            reason = f"API error: {type(exc).__name__}: {exc}"[:200]
            print(f"  ! {reason}", file=sys.stderr)
            outcomes.append({"status": "error", "filename": rel, "reason": reason})
            continue

        if decision.get("status") == "filed":
            outcome = apply_in_place(path, decision, index, processing_date)
        else:
            outcome = {"status": "unfileable", "filename": rel,
                       "reason": decision.get("reason", "No reason provided.")}
            print(f"  · Not enriched: {outcome['reason']}")

        if outcome["status"] == "unfileable":
            state[rel] = {"sha256": digest, "reason": outcome["reason"],
                          "date": processing_date}
        else:
            state.pop(rel, None)
            index = load_index()
            if reconcile_index(index):
                save_index(index)
        outcomes.append(outcome)

    if state != state_before:
        save_unfileable_state(state)
    return outcomes
