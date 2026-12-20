"""The run's record: touched files, commit message, commit and push."""

from __future__ import annotations

import sys
from pathlib import Path

import git

# Every file the current run wrote or deleted. The commit stages exactly these,
# so unrelated changes in the working tree (e.g. `.obsidian/`) are never swept
# into a `chore(llm):` commit.
_TOUCHED: set[Path] = set()


def touch(path: Path) -> None:
    """Record that the run wrote or deleted ``path``."""
    _TOUCHED.add(Path(path))


def format_outcome_line(outcome: dict) -> str:
    if outcome["status"] == "filed":
        return f"organize {outcome['filename']} → {outcome['target_path']}"
    if outcome["status"] == "error":
        return f"error {outcome['filename']} — {outcome['reason']}"
    if outcome["status"] == "enriched":
        hint = f" — {outcome['hint']}" if outcome.get("hint") else ""
        return f"enrich {outcome['filename']} in place{hint}"
    if outcome["status"] == "moc":
        return f"create MOC {outcome['target_path']}"
    if outcome["status"] == "synced":
        return f"sync {outcome['filename']} frontmatter with its folder"
    return f"unfileable {outcome['filename']} — {outcome['reason']}"


def build_commit_message(outcomes: list[dict]) -> str:
    if len(outcomes) == 1:
        return f"chore(llm): {format_outcome_line(outcomes[0])}"

    inbox_only = all(o["status"] in ("filed", "unfileable", "error")
                     and "/" not in o["filename"] for o in outcomes)
    header = (f"chore(llm): process {len(outcomes)} inbox notes" if inbox_only
              else f"chore(llm): {len(outcomes)} vault updates")
    body = "\n".join(f"- {format_outcome_line(o)}" for o in outcomes)
    return f"{header}\n\n{body}"


def stageable(repo: git.Repo, paths) -> list[str]:
    """``paths`` as repo-relative POSIX strings, keeping only those git can
    stage: files that exist, or deletions of files git tracks. A note created
    and filed within one local run was never tracked, so its Inbox path is
    neither."""
    root = Path(repo.working_tree_dir or ".").resolve()
    rels = sorted({Path(p).resolve().relative_to(root).as_posix() for p in paths})
    missing = [rel for rel in rels if not (root / rel).exists()]
    tracked = set(repo.git.ls_files("--", *missing).splitlines()) if missing else set()
    return [rel for rel in rels if (root / rel).exists() or rel in tracked]


def commit_and_push(repo: git.Repo, message: str, paths) -> bool:
    """Commit the run and push it. Returns ``False`` if the push never landed.

    Only ``paths`` (the files the run wrote or deleted) are staged; anything
    else changed in the working tree stays out of the commit.

    A push is typically rejected because the user pushed while the run was in
    progress; the run's commit is then rebased onto the new remote head and
    pushed once more. If that fails too, the caller must fail the job — a green
    run whose work never reached the remote would be silently lost.
    """
    rels = stageable(repo, paths)
    if rels:
        repo.git.add("-A", "--", *rels)
    if not repo.git.diff("--cached", "--name-only").strip():
        print("No changes to commit.")
        return True
    repo.git.commit("-m", message)
    try:
        repo.git.push()
        print("Pushed changes to remote.")
        return True
    except git.GitCommandError as exc:
        print(f"! Push rejected, rebasing onto the remote and retrying: {exc}",
              file=sys.stderr)

    try:
        repo.git.pull("--rebase")
    except git.GitCommandError as exc:
        print(f"! Rebase onto the remote failed: {exc}", file=sys.stderr)
        try:
            repo.git.rebase("--abort")
        except git.GitCommandError:
            pass  # no rebase in progress (e.g. the fetch itself failed)
        return False
    try:
        repo.git.push()
        print("Pushed changes to remote (after rebase).")
        return True
    except git.GitCommandError as exc:
        print(f"! Push failed after rebase: {exc}", file=sys.stderr)
        return False
