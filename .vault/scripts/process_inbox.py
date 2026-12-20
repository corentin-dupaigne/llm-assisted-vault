#!/usr/bin/env python3
"""LLM-assisted PARA filing for the vault Inbox.

Reads every Markdown note dropped in ``Inbox/``, asks Claude to classify and
enrich it according to the PARA method using ``vault.index.json`` as the sole
source of truth, then files the note, updates the index, and commits the run.

This file is the entry point (``main``, ``dry_run``, the CLI); the pipeline
itself lives in ``vaultlib/``, one module per concern. Its public names are
re-exported here for ``eval.py``, ``vault_lint.py`` and the tests.

Invariants (see CLAUDE.md):
- Only files inside ``Inbox/`` are ever moved. Outside it, a filed note is
  only modified to add missing metadata once (hand-filed notes) or to keep its
  ``para``/``project``/``area`` in sync with its folder.
- ``Atlas/``, ``Templates/`` and ``Attachments/`` are never touched.
- Nothing is ever deleted; links are only added from the new note outward.
- No API call is made when the Inbox is empty (controlled cost).
"""

from __future__ import annotations

import sys
from pathlib import Path

# `vaultlib/` sits next to this script; make it importable however the script
# is loaded (CLI, `uv run`, or the tests' importlib loader).
sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
from datetime import date  # noqa: E402

import git  # noqa: E402
from anthropic import Anthropic  # noqa: E402
from vaultlib import paths  # noqa: E402
from vaultlib.enrich import *  # noqa: E402, F403
from vaultlib.enrich import ENRICH_MAX_PER_RUN, find_unenriched, process_in_place  # noqa: E402
from vaultlib.filing import *  # noqa: E402, F403
from vaultlib.filing import process_notes  # noqa: E402
from vaultlib.gitops import *  # noqa: E402, F403
from vaultlib.gitops import _TOUCHED, build_commit_message, commit_and_push  # noqa: E402
from vaultlib.index import *  # noqa: E402, F403
from vaultlib.index import (  # noqa: E402
    load_index,
    prune_unfileable_state,
    reconcile_index,
    save_index,
    sync_all_placement_frontmatter,
    sync_projects,
)
from vaultlib.llm import *  # noqa: E402, F403
from vaultlib.mocs import *  # noqa: E402, F403
from vaultlib.mocs import create_mocs  # noqa: E402
from vaultlib.notes import *  # noqa: E402, F403
from vaultlib.placement import *  # noqa: E402, F403
from vaultlib.schema import *  # noqa: E402, F403

# Module paths that point into the vault; a dry run points them at a copy.
_VAULT_PATH_NAMES = ("REPO_ROOT", "INBOX_DIR", "PROJECTS_DIR", "AREAS_DIR", "ATLAS_DIR",
                     "MOC_TEMPLATE_PATH", "INDEX_PATH", "UNFILEABLE_STATE_PATH")

# What a dry run copies: everything the pipeline reads or writes.
_DRY_RUN_DIRS = ("Inbox", "Projects", "Areas", "Resources", "Archive", "Atlas", "Templates")


def dry_run() -> int:
    """Run the whole pipeline against a throwaway copy of the vault.

    The model is called as usual, so the decisions are real, but every write
    lands in the copy, which is deleted afterwards: the vault, its index and
    its state files are left exactly as they were, and nothing is committed.
    Prints the commit message the run would have made.
    """
    saved = {name: getattr(paths, name) for name in _VAULT_PATH_NAMES}
    with tempfile.TemporaryDirectory(prefix="vault-dry-run-") as tmp:
        root = Path(tmp)
        for name in _DRY_RUN_DIRS:
            if (paths.REPO_ROOT / name).is_dir():
                shutil.copytree(paths.REPO_ROOT / name, root / name)
        for state in (paths.INDEX_PATH, paths.UNFILEABLE_STATE_PATH):
            if state.is_file():
                shutil.copy(state, root / state.name)
        for name, value in {
            "REPO_ROOT": root,
            "INBOX_DIR": root / "Inbox",
            "PROJECTS_DIR": root / "Projects",
            "AREAS_DIR": root / "Areas",
            "ATLAS_DIR": root / "Atlas",
            "MOC_TEMPLATE_PATH": root / "Templates" / "moc.md",
            "INDEX_PATH": root / paths.INDEX_PATH.name,
            "UNFILEABLE_STATE_PATH": root / paths.UNFILEABLE_STATE_PATH.name,
        }.items():
            setattr(paths, name, value)
        try:
            print("Dry run: working on a temporary copy; the vault is not modified.")
            return main(commit=False, report=True)
        finally:
            for name, value in saved.items():
                setattr(paths, name, value)


def main(commit: bool = True, report: bool = False) -> int:
    """Run the pipeline. ``commit=False`` leaves the changes in the working
    tree; ``report`` prints the commit message the run makes (or would make)."""
    processing_date = date.today().isoformat()
    _TOUCHED.clear()

    # Step 0 — Verify the vault, every push. Keep each filed note's para/project/
    # area frontmatter in sync with its folder, sync the active
    # projects from the Projects/ folder and reconcile every filed note's entry
    # with its on-disk frontmatter, title and location, so manual edits reach the
    # index even when the Inbox is empty (no API call is made here). process_notes
    # reloads the index from disk per note, so persist the correction first.
    outcomes: list[dict] = sync_all_placement_frontmatter()
    index = load_index()
    index_changed = sync_projects(index)
    index_changed |= reconcile_index(index)
    if index_changed:
        save_index(index)
        print("Index verified and updated to match the vault's on-disk state.")
    if prune_unfileable_state():
        print("Dropped unfileable state for notes no longer in the Inbox.")

    # Step 1–2 — File the Inbox, then enrich notes filed by hand. Guarded: with
    # nothing to do there is no API call (controlled cost), but the
    # reconciliation above still ran.
    inbox_notes = sorted(p for p in paths.INBOX_DIR.glob("*.md") if p.is_file())
    to_enrich = find_unenriched()
    if inbox_notes or to_enrich:
        system_prompt = paths.SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
        client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    if inbox_notes:
        print(f"Processing {len(inbox_notes)} note(s) from Inbox...")
        outcomes += process_notes(client, system_prompt, inbox_notes, processing_date)
    else:
        print("Inbox is empty. Nothing to file.")
    if to_enrich:
        batch = to_enrich[:ENRICH_MAX_PER_RUN]
        later = len(to_enrich) - len(batch)
        print(f"Enriching {len(batch)} note(s) filed by hand"
              + (f" ({later} more on later runs)..." if later else "..."))
        outcomes += process_in_place(client, system_prompt, batch, processing_date)

    # Step 2b — Maps of Content for domains that grew enough (no API call).
    index = load_index()
    moc_outcomes = create_mocs(index, processing_date)
    if moc_outcomes:
        save_index(index)
        outcomes += moc_outcomes

    # Step 3 — Commit and push the whole run as one record. When nothing was
    # filed, only the index correction (if any) is recorded; commit_and_push is a
    # no-op when the tree is clean, so a fully in-sync vault pushes nothing.
    message = (build_commit_message(outcomes) if outcomes
               else "chore(llm): reconcile vault index")
    if report:
        print("\nCommit message:" if _TOUCHED else "\nNothing would be committed.")
        if _TOUCHED:
            print(message)
    if commit:
        repo = git.Repo(paths.REPO_ROOT)
        if not commit_and_push(repo, message, _TOUCHED):
            return 1

    # Fail the job (after committing what did succeed) when a note hit an API
    # error, so the failure is visible; the note stays in the Inbox for a retry.
    if any(o["status"] == "error" for o in outcomes):
        return 1
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--no-commit", action="store_true",
                      help="file the notes but do not commit or push")
    mode.add_argument("--dry-run", action="store_true",
                      help="classify and report on a temporary copy; write nothing")
    return parser.parse_args(argv)

if __name__ == "__main__":
    args = parse_args()
    if args.dry_run:
        sys.exit(dry_run())
    sys.exit(main(commit=not args.no_commit, report=args.no_commit))
