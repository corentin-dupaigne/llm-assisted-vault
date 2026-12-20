"""Run modes: a commit holds only the run's own files; --dry-run writes nothing."""

from __future__ import annotations

import pytest
from test_robustness import RESOURCE_DECISION, FakeClient


def test_commit_stages_only_the_files_the_run_touched(git_vault, monkeypatch):
    gv = git_vault
    gv.drop_note("idea.md", "A captured thought.\n")
    gv.repo.git.add(A=True)
    gv.repo.git.commit("-m", "capture idea")
    gv.repo.git.push()
    # Unrelated work in progress, tracked and untracked.
    (gv.root / "Resources" / ".gitkeep").write_text("edited\n", encoding="utf-8")
    (gv.root / "scratch.txt").write_text("not mine\n", encoding="utf-8")
    monkeypatch.setattr(gv.module, "Anthropic", lambda: FakeClient(dict(RESOURCE_DECISION)))

    assert gv.module.main(commit=True) == 0

    files = gv.remote_files()
    assert "Resources/idea.md" in files and "Inbox/idea.md" not in files
    assert "scratch.txt" not in files
    changed = gv.repo.git.status("--porcelain").splitlines()
    assert " M Resources/.gitkeep" in changed and "?? scratch.txt" in changed


def test_stageable_skips_a_deleted_path_git_never_tracked(git_vault):
    gv = git_vault
    note = gv.drop_note("local.md", "Never committed.\n")
    note.unlink()
    kept = gv.root / "Resources" / "kept.md"
    kept.write_text("Kept.\n", encoding="utf-8")

    assert gv.module.stageable(gv.repo, [note, kept]) == ["Resources/kept.md"]


def test_dry_run_reports_and_leaves_the_vault_untouched(vault, monkeypatch, capsys):
    note = vault.drop_note("idea.md", "A captured thought.\n")
    index_before = vault.index_path.read_text(encoding="utf-8")
    client = FakeClient(dict(RESOURCE_DECISION))
    monkeypatch.setattr(vault.module, "Anthropic", lambda: client)

    assert vault.module.dry_run() == 0

    assert client.calls == 1, "a dry run still asks the model"
    assert note.exists()
    assert not (vault.root / "Resources" / "idea.md").exists()
    assert vault.index_path.read_text(encoding="utf-8") == index_before
    assert not (vault.root / "unfileable.json").exists()
    # The real paths are restored after the run.
    assert vault.module.paths.INBOX_DIR == vault.inbox
    out = capsys.readouterr().out
    assert "chore(llm): organize idea.md → Resources/idea.md" in out


def test_dry_run_and_no_commit_are_exclusive(vault):
    args = vault.module.parse_args(["--no-commit"])
    assert args.no_commit and not args.dry_run
    with pytest.raises(SystemExit):
        vault.module.parse_args(["--no-commit", "--dry-run"])
