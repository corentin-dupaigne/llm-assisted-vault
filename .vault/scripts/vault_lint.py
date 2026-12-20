#!/usr/bin/env python3
"""Report convention problems in the vault (read-only, no API call).

The pipeline enforces the conventions on what the *model* produces, and keeps
placement fields in sync with folders, but it never rewrites what you wrote.
This lists what drifted so you can fix it by hand (or settle a spelling in
``.vault/aliases.json``):

- labels: near-duplicate domains/tags, a domain also used as a tag, labels
  that break the lowercase-hyphen format;
- schema: missing mandatory fields, an unknown ``para``;
- placement: ``para``/``project``/``area`` that disagree with the folder;
- structure: a second frontmatter block, a leaked ``## key: value`` heading;
- templates: a template whose fixed frontmatter would break the schema;
- titles: generic filenames (``Untitled``, ``notes``, ...).

    uv run --project .vault python .vault/scripts/vault_lint.py

Exits 1 when anything is reported, 0 otherwise.
"""

from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import process_inbox as pi  # noqa: E402

# Filenames that say nothing about the note.
GENERIC_TITLE_RE = re.compile(
    r"^(untitled|new note|note|notes|draft|temp|tmp|test|todo|ignore|issues|"
    r"overview|roadmap|readme|index|misc)( \d+)?$", re.IGNORECASE)
_MANDATORY_KEYS = "|".join(sorted({*pi.MANDATORY_FIELDS, "area"}))
# A frontmatter line that mdformat turned into a heading.
LEAKED_HEADING_RE = re.compile(rf"^#+ ({_MANDATORY_KEYS}):", re.MULTILINE)
# A second `---` block right at the top of the body.
SECOND_BLOCK_RE = re.compile(r"^\s*---\n(?:[A-Za-z_][\w-]*\s*:.*\n)+---\n")
# A Templater expression: its value is only known when the template runs.
TEMPLATER_RE = re.compile(r"<%")


def _frontmatter(path: Path) -> tuple[dict, str, bool]:
    """``(values, body, has_block)`` of a note."""
    inner, body = pi.split_frontmatter(pi.read_note(path))
    return (pi.parse_frontmatter(inner)[1] if inner else {}), body, inner is not None


def _tags(values: dict) -> list[str]:
    tags = values.get("tags")
    if isinstance(tags, list):
        return [str(t) for t in tags]
    return [str(tags)] if tags else []


def check_notes(notes: dict[str, Path]) -> dict[str, list[str]]:
    """Per-note checks; returns ``{section: [finding, ...]}``."""
    report: dict[str, list[str]] = defaultdict(list)
    for rel, path in sorted(notes.items()):
        values, body, has_block = _frontmatter(path)

        if GENERIC_TITLE_RE.match(path.stem.strip()):
            report["titles"].append(f"{rel}: generic title")

        if LEAKED_HEADING_RE.search(body):
            report["structure"].append(f"{rel}: frontmatter key leaked into a heading")
        if SECOND_BLOCK_RE.match(body):
            report["structure"].append(f"{rel}: second frontmatter block")

        if not has_block or str(values.get("llm") or "").lower() == "skip":
            continue  # nothing filed by the schema to check
        missing = [k for k in pi.MANDATORY_FIELDS if k not in values]
        if missing:
            report["schema"].append(f"{rel}: missing {', '.join(missing)}")
        para = values.get("para")
        if para is not None and para not in pi.ALLOWED_PARA_ROOTS:
            report["schema"].append(f"{rel}: unknown para {para!r}")

        domain = values.get("domain")
        labels = ([str(domain)] if domain else []) + _tags(values)
        bad = [label for label in labels if not pi.LABEL_RE.match(label)]
        if bad:
            report["labels"].append(f"{rel}: not lowercase-hyphen: {', '.join(bad)}")
        if domain and str(domain) in _tags(values):
            report["labels"].append(f"{rel}: domain {domain!r} is also a tag")

        if "para" in values:
            want = dict(zip(("para", "project", "area"), pi.placement_of(rel), strict=True))
            wrong = [f"{k}={values.get(k)!r} (folder says {want[k]!r})"
                     for k in want if (values.get(k) or None) != want[k]]
            if wrong:
                report["placement"].append(f"{rel}: {'; '.join(wrong)}")
    return report


def check_label_drift(notes: dict[str, Path]) -> list[str]:
    """Near-duplicate spellings across all domains and tags in use."""
    domain_use: Counter[str] = Counter()
    tag_use: Counter[str] = Counter()
    for path in notes.values():
        values, _, _ = _frontmatter(path)
        if values.get("domain"):
            domain_use[str(values["domain"])] += 1
        tag_use.update(_tags(values))

    groups: dict[str, set[str]] = defaultdict(set)
    for label in [*domain_use, *tag_use]:
        groups[pi.label_key(label)].add(label)
    findings = []
    for group in sorted(sorted(g) for g in groups.values() if len(g) > 1):
        uses = [f"{label} (domain×{domain_use[label]}, tag×{tag_use[label]})"
                for label in group]
        findings.append("near-duplicates: " + "  ~  ".join(uses))
    return findings


def check_templates(templates_dir: Path, domains_in_use: set[str]) -> list[str]:
    """Fixed (non-Templater) frontmatter values in templates that would break
    the schema once a note made from them is filed. MOC templates are skipped:
    MOCs live in ``Atlas/`` and are not filed notes."""
    findings: list[str] = []
    if not templates_dir.is_dir():
        return findings
    for path in sorted(templates_dir.glob("*.md")):
        text = pi.TEMPLATER_BLOCK_RE.sub("", pi.read_note(path))
        inner, _ = pi.split_frontmatter(text)
        if inner is None:
            continue
        fixed = {k: v for k, v in pi.parse_frontmatter(inner)[1].items()
                 if not TEMPLATER_RE.search(str(v))}
        if fixed.get("type") == "moc":
            continue
        rel = f"{templates_dir.name}/{path.name}"
        para = fixed.get("para")
        if para is not None and para not in pi.ALLOWED_PARA_ROOTS:
            findings.append(f"{rel}: unknown para {para!r}")
        for tag in _tags(fixed):
            if not pi.LABEL_RE.match(tag):
                findings.append(f"{rel}: tag {tag!r} is not lowercase-hyphen")
            if tag in domains_in_use:
                findings.append(f"{rel}: tag {tag!r} is a domain; filed notes would "
                                f"carry it as both domain and tag")
        dates = [k for k in fixed if k in ("date", pi.DATE_FROM_FIELD)]
        if len(dates) > 1:
            findings.append(f"{rel}: sets both {' and '.join(dates)}")
    return findings


def lint() -> dict[str, list[str]]:
    notes = pi.scan_filed_notes()
    report = check_notes(notes)
    report["labels"] += check_label_drift(notes)
    domains = {str(v) for p in notes.values() if (v := _frontmatter(p)[0].get("domain"))}
    report["templates"] += check_templates(pi.paths.REPO_ROOT / "Templates", domains)
    return {section: findings for section, findings in report.items() if findings}


def main() -> int:
    report = lint()
    if not report:
        print("No convention problems found.")
        return 0
    for section in ("schema", "placement", "structure", "labels", "templates", "titles"):
        findings = report.get(section)
        if findings:
            print(f"\n{section} ({len(findings)})")
            for finding in findings:
                print(f"  {finding}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
