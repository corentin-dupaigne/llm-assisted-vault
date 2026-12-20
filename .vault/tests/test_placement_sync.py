"""A filed note's para/project/area frontmatter follows its folder (no API call)."""

from __future__ import annotations


def _write(vault, rel: str, text: str):
    path = vault.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


FM = ("---\ndomain: kubernetes\ntags: [storage]\ndate: 2026-06-04\n"
      "para: Projects\nproject: cka\ndifficulty: hard\n---\nBody stays.\n")


def test_note_moved_out_of_a_project_gets_its_fields_fixed(vault):
    path = _write(vault, "Resources/PV.md", FM)

    outcome = vault.module.sync_placement_frontmatter("Resources/PV.md", path)

    assert outcome == {"status": "synced", "filename": "Resources/PV.md"}
    assert path.read_text(encoding="utf-8") == (
        "---\ndomain: kubernetes\ntags: [storage]\ndate: 2026-06-04\n"
        "para: Resources\nproject: null\ndifficulty: hard\n---\nBody stays.\n")


def test_note_moved_into_an_area_folder_gains_area_and_loses_project(vault):
    path = _write(vault, "Areas/health/PV.md", FM)

    vault.module.sync_placement_frontmatter("Areas/health/PV.md", path)

    text = path.read_text(encoding="utf-8")
    assert "para: Areas\nproject: null\n" in text and "area: health\n---\n" in text


def test_area_is_dropped_when_the_note_leaves_the_area(vault):
    path = _write(vault, "Resources/Sleep.md",
                  "---\ndomain: health\ntags: []\npara: Areas\nproject: null\n"
                  "area: health\n---\nBody.\n")

    vault.module.sync_placement_frontmatter("Resources/Sleep.md", path)

    assert path.read_text(encoding="utf-8") == (
        "---\ndomain: health\ntags: []\npara: Resources\nproject: null\n---\nBody.\n")


def test_matching_skipped_and_schema_less_notes_are_untouched(vault):
    ok = _write(vault, "Projects/cka/PV.md", FM)
    skip = _write(vault, "Resources/Skip.md", FM.replace("---\nBody", "llm: skip\n---\nBody"))
    bare = _write(vault, "Archive/Old.md", "---\ntitle: old\n---\nBody.\n")
    equivalent = _write(vault, "Resources/Null.md",
                        "---\ndomain: x\npara: Resources\nproject: ~\n---\nBody.\n")

    for rel, path in [("Projects/cka/PV.md", ok), ("Resources/Skip.md", skip),
                      ("Archive/Old.md", bare), ("Resources/Null.md", equivalent)]:
        before = path.read_text(encoding="utf-8")
        assert vault.module.sync_placement_frontmatter(rel, path) is None
        assert path.read_text(encoding="utf-8") == before


def test_main_syncs_and_reports_it_in_the_commit_message(vault, capsys):
    path = _write(vault, "Resources/PV.md", FM)

    assert vault.module.main(commit=False, report=True) == 0

    assert "para: Resources\n" in path.read_text(encoding="utf-8")
    out = capsys.readouterr().out
    assert "sync Resources/PV.md frontmatter with its folder" in out
