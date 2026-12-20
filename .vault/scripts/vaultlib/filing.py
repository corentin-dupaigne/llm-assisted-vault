"""Filing Inbox notes."""

from __future__ import annotations

import sys
from pathlib import Path

from anthropic import Anthropic, APIError

from . import paths
from .gitops import touch
from .index import (
    content_hash,
    load_index,
    load_unfileable_state,
    save_index,
    save_unfileable_state,
)
from .llm import classify_note
from .notes import (
    build_links_section,
    format_markdown,
    merge_frontmatter,
    read_note,
    resolve_wikilinks,
    split_frontmatter,
    title_from_stem,
    title_to_filename,
)
from .placement import (
    build_target_path,
    invented_folder,
    reconcile_placement,
    resolve_safe_target,
    unique_destination,
)
from .schema import ALLOWED_PARA_ROOTS


def _rejected(md_file: Path, reason: str) -> dict:
    """Outcome for a filing decision refused by the code-side checks. The note
    stays in the Inbox and the specific reason reaches the commit message."""
    print(f"  ! Rejected {md_file.name}: {reason}. Left in Inbox.")
    return {
        "status": "unfileable",
        "filename": md_file.name,
        "reason": f"rejected: {reason}",
    }


def apply_filed(md_file: Path, decision: dict, index: dict,
                processing_date: str) -> dict:
    """Enrich and move a filed note; update the index in place.

    Returns the outcome dict for the commit message: ``status == "filed"`` on
    success, or ``"unfileable"`` with the rejection reason when the decision
    fails a safety check (in which case the note is left in the Inbox and the
    index is untouched).
    """
    domain = str(decision.get("domain") or "")
    para = decision.get("para")
    target_path = decision.get("target_path")

    missing = [name for name, value in (("domain", domain),
                                        ("target_path", target_path)) if not value]
    if missing:
        return _rejected(md_file, f"model omitted {', '.join(missing)}")
    if para not in ALLOWED_PARA_ROOTS:
        return _rejected(md_file, f"invalid para {para!r} from model")

    tags = decision.get("tags") or []
    project = decision.get("project")
    area = decision.get("area")
    # Validate the model's links against the index and reduce them to bare,
    # resolvable [[Title]] wikilinks (the filename is the readable title now).
    wikilinks = resolve_wikilinks(decision.get("wikilinks") or [], index)

    original = read_note(md_file)

    # The note's human-readable name is its Inbox filename. The destination
    # filename is derived from it — kept readable and Obsidian-safe rather than
    # slugified — so the note reads as its title across Obsidian and resolves as a
    # bare [[wikilink]]. The model's target_path is only a completeness signal;
    # the actual filename is taken from the title in code.
    title = title_from_stem(md_file.stem)
    filename = title_to_filename(title)

    # Capture-time placement override: a note's own frontmatter wins over the
    # model for where it is filed. Reconcile para/project *before* composing the
    # destination so the written frontmatter, the physical location and the index
    # all agree. Rules: an explicit `para`/`project` in the note overrides the
    # model's; a reroute to a *different* root drops the model's project (a flat
    # root carries none); and `Projects` without a project is incoherent → below.
    para, project, area = reconcile_placement(original, para, project, area)

    invented = invented_folder(original, para, project, area, index)
    if invented:
        return _rejected(md_file, invented)
    placement = build_target_path(para, project, filename, area)
    if placement is None:
        return _rejected(md_file, f"inconsistent placement (para={para!r}, "
                                  f"project={project!r})")
    dest = resolve_safe_target(placement)
    if dest is None:
        return _rejected(md_file, f"placement {placement!r} is outside the "
                                  f"allowed PARA roots")

    # Merge the mandatory metadata into any frontmatter the note already carries
    # (templated notes bring their own); existing fields are kept verbatim, only
    # missing mandatory ones are added — so we never stack two `---` blocks. The
    # reconciled para/project are passed in so a freshly added project field is
    # coherent with the chosen root.
    frontmatter, note_body, effective = merge_frontmatter(
        original, domain=domain, tags=tags, date=processing_date,
        para=para, project=project, area=area,
    )

    # Format the Markdown body (captured content + generated Links section) but
    # keep the merged frontmatter out of the formatter, then reattach it.
    markdown_body = note_body
    if wikilinks:
        markdown_body += build_links_section(wikilinks)
    markdown_body = format_markdown(markdown_body)

    body = frontmatter + markdown_body

    dest = unique_destination(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(body, encoding="utf-8")
    md_file.unlink()  # remove from Inbox only — the source we just relocated
    touch(dest)
    touch(md_file)

    rel_dest = dest.relative_to(paths.REPO_ROOT).as_posix()

    # --- Index update --------------------------------------------------------
    # Mirror the note's effective metadata (existing frontmatter wins over the
    # model's values for any field the note already defined) into the index.
    eff_domain = effective["domain"] or domain
    eff_tags = effective["tags"] or []
    index.setdefault("notes", []).append({
        "title": title,
        "path": rel_dest,
        "domain": eff_domain,
        "tags": eff_tags,
        "para": effective["para"],
        "project": effective["project"],
        "date": effective["date"],
        **({"area": effective["area"]} if effective["area"] else {}),
    })

    domains = index.setdefault("domains", [])
    if eff_domain and eff_domain not in domains:
        domains.append(eff_domain)

    index_tags = index.setdefault("tags", [])
    for tag in eff_tags:
        if tag not in index_tags:
            index_tags.append(tag)

    print(f"  ✓ Filed {md_file.name} → {rel_dest}")
    return {
        "status": "filed",
        "filename": md_file.name,
        "target_path": rel_dest,
    }


def process_notes(client: Anthropic, system_prompt: str,
                  inbox_notes: list[Path], processing_date: str) -> list[dict]:
    """Classify, enrich and file each Inbox note. Returns per-note outcomes.

    This is the pure pipeline (Steps 1–2): no git side effects, so it can be
    driven directly by tests against an isolated vault.

    Notes are skipped without an API call when they are empty or when they are
    byte-for-byte what a previous run already found unfileable; editing such a
    note makes it eligible again. An API failure on one note is recorded as an
    ``error`` outcome (not cached) so the rest of the run still lands.
    """
    outcomes: list[dict] = []
    state = load_unfileable_state()
    state_before = dict(state)

    for md_file in inbox_notes:
        print(f"- {md_file.name}")
        content = read_note(md_file)

        if not split_frontmatter(content)[1].strip():
            print("  · Skipped: empty note (no API call).")
            continue
        digest = content_hash(content)
        if state.get(md_file.name, {}).get("sha256") == digest:
            print("  · Skipped: unchanged since it was found unfileable "
                  "(edit the note to retry).")
            continue

        index = load_index()
        try:
            decision = classify_note(client, system_prompt, content, index)
        except APIError as exc:
            reason = f"API error: {type(exc).__name__}: {exc}"[:200]
            print(f"  ! {reason}", file=sys.stderr)
            outcomes.append({"status": "error", "filename": md_file.name,
                             "reason": reason})
            continue

        if decision.get("status") == "filed":
            outcome = apply_filed(md_file, decision, index, processing_date)
            if outcome["status"] == "filed":
                save_index(index)
        else:
            # Step 2 (unfileable) — leave the note in Inbox, print the reason.
            reason = decision.get("reason", "No reason provided.")
            print(f"  · Unfileable: {reason}")
            outcome = {"status": "unfileable", "filename": md_file.name,
                       "reason": reason}

        if outcome["status"] == "unfileable":
            state[md_file.name] = {"sha256": digest, "reason": outcome["reason"],
                                   "date": processing_date}
        else:
            state.pop(md_file.name, None)
        outcomes.append(outcome)

    if state != state_before:
        save_unfileable_state(state)
    return outcomes
