"""The convention report (read-only, no API)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

LINT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "vault_lint.py"

GOOD = ("---\ndomain: networking\ntags: [tcp]\ndate: 2026-06-04\n"
        "para: Resources\nproject: null\n---\nBody.\n")


@pytest.fixture
def lint(vault):
    """vault_lint bound to the test vault's (path-redirected) pipeline module."""
    spec = importlib.util.spec_from_file_location("vault_lint", LINT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["vault_lint"] = module
    spec.loader.exec_module(module)
    assert module.pi is vault.module
    return module


def _write(vault, rel: str, text: str) -> Path:
    path = vault.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_clean_vault_reports_nothing(vault, lint, capsys):
    _write(vault, "Resources/TCP.md", GOOD)
    assert lint.lint() == {}
    assert lint.main() == 0
    assert "No convention problems" in capsys.readouterr().out


def test_each_check_reports_its_problem(vault, lint):
    _write(vault, "Resources/Untitled.md", GOOD)
    _write(vault, "Resources/Leak.md", GOOD.replace("Body.", "## domain: golang\nBody."))
    _write(vault, "Resources/Twice.md", GOOD.replace("Body.", "---\ndomain: x\n---\nBody."))
    _write(vault, "Resources/Missing.md", "---\ndomain: networking\npara: Resources\n---\nB.\n")
    _write(vault, "Resources/Moved.md", GOOD.replace("para: Resources", "para: Archive"))
    _write(vault, "Resources/Labels.md",
           GOOD.replace("tags: [tcp]", "tags: [networking, Dev_Ops, dev-op]"))
    _write(vault, "Resources/Skip.md", "---\npara: Nowhere\nllm: skip\n---\nB.\n")

    report = lint.lint()

    assert report["titles"] == ["Resources/Untitled.md: generic title"]
    assert report["structure"] == [
        "Resources/Leak.md: frontmatter key leaked into a heading",
        "Resources/Twice.md: second frontmatter block",
    ]
    assert report["schema"] == ["Resources/Missing.md: missing tags, date, project"]
    assert report["placement"] == [
        "Resources/Moved.md: para='Archive' (folder says 'Resources')"]
    labels = report["labels"]
    assert "Resources/Labels.md: not lowercase-hyphen: Dev_Ops" in labels
    assert "Resources/Labels.md: domain 'networking' is also a tag" in labels
    assert not any("Skip.md" in f for findings in report.values() for f in findings)


def test_templates_are_checked_against_the_schema(vault, lint):
    _write(vault, "Resources/Two Sum.md", GOOD.replace("networking", "leetcode"))
    _write(vault, "Templates/leetcode.md",
           "<%*\nconst name = await tp.system.prompt('x');\n-%>\n"
           "---\ntags: [leetcode]\ncreated: <% tp.date.now() %>\n---\n# <% name %>\n")
    _write(vault, "Templates/moc.md", "---\ntype: moc\ntags: [leetcode]\n---\n")
    _write(vault, "Templates/dated.md", "---\ndate: 2026-01-01\ncreated: 2026-01-01\n---\n")

    assert lint.lint()["templates"] == [
        "Templates/dated.md: sets both date and created",
        "Templates/leetcode.md: tag 'leetcode' is a domain; filed notes would "
        "carry it as both domain and tag",
    ]


def test_main_exits_1_and_prints_sections(vault, lint, capsys):
    _write(vault, "Resources/Untitled.md", GOOD)
    assert lint.main() == 1
    assert "titles (1)" in capsys.readouterr().out
