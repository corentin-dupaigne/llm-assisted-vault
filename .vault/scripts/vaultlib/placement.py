"""Where a note may go: path safety and placement decisions."""

from __future__ import annotations

from pathlib import Path

from . import paths
from .notes import parse_frontmatter, split_frontmatter
from .schema import ALLOWED_PARA_ROOTS


def resolve_safe_target(target_path: str) -> Path | None:
    """Resolve ``target_path`` and confirm it lands inside an allowed PARA root.

    Returns the absolute path, or ``None`` if the path is malformed, escapes the
    repo, or points at a forbidden area. Defensive: protects against the model
    returning a path into Atlas/Templates/Attachments/Inbox or outside the vault.
    """
    if not target_path or not target_path.endswith(".md"):
        return None

    rel = Path(target_path)
    if rel.is_absolute():
        return None

    candidate = (paths.REPO_ROOT / rel).resolve()
    try:
        relative = candidate.relative_to(paths.REPO_ROOT)
    except ValueError:
        return None  # escapes the repo via ../

    if not relative.parts or relative.parts[0] not in ALLOWED_PARA_ROOTS:
        return None

    return candidate


def build_target_path(para: str, project: str | None, filename: str,
                      area: str | None = None) -> str | None:
    """Compose a repo-relative target path from placement fields + filename.

    ``Projects`` notes live one subfolder deep (``Projects/<project>/file.md``);
    ``Areas`` notes in their area's subfolder when they have one
    (``Areas/<area>/file.md``), else at the ``Areas/`` root; the other PARA
    roots are flat. Returns a POSIX path string, or ``None`` when
    the inputs are inconsistent (an unknown root, a missing filename, or
    ``para == "Projects"`` with no project). Path *safety* — escapes, forbidden
    roots — is still enforced afterwards by ``resolve_safe_target``.
    """
    if para not in ALLOWED_PARA_ROOTS or not filename:
        return None
    if para == "Projects":
        if not project:
            return None
        return f"Projects/{project}/{filename}"
    if para == "Areas" and area:
        return f"Areas/{area}/{filename}"
    return f"{para}/{filename}"


def reconcile_placement(original: str, model_para: str,
                        model_project: str | None,
                        model_area: str | None = None
                        ) -> tuple[str, str | None, str | None]:
    """Let a note's own frontmatter override the model's placement.

    Returns the ``(para, project, area)`` that win. A note captured with an
    explicit ``para`` (and optionally ``project``/``area``) is filed where it
    says, not where the model guessed — this is the deterministic, opt-in escape
    hatch for the cases where the human disagrees with the classifier (e.g.
    durable reference that relates to an active project but belongs in
    ``Resources``). Rules:

    - an explicit valid ``para`` in the note wins;
    - rerouting to a *different* root than the model chose drops the model's
      project and area association;
    - an explicit ``project``/``area`` in the note wins over the model's.

    Only ``Projects`` carries a project and only ``Areas`` an area; the caller
    rejects the incoherent ``Projects``-without-a-project case.
    """
    inner, _ = split_frontmatter(original)
    user_fm = parse_frontmatter(inner)[1] if inner else {}

    para, project, area = model_para, model_project, model_area
    user_para = user_fm.get("para")
    if user_para in ALLOWED_PARA_ROOTS:
        para = user_para
        if user_para != model_para:
            project = area = None
    if "project" in user_fm:
        project = user_fm["project"] or None
    if "area" in user_fm:
        area = user_fm["area"] or None
    if para != "Projects":
        project = None
    if para != "Areas":
        area = None
    return para, project, area


def unique_destination(dest: Path) -> Path:
    """Never overwrite an already-filed note (immutability). Add a suffix."""
    if not dest.exists():
        return dest
    stem, suffix, parent = dest.stem, dest.suffix, dest.parent
    counter = 2
    while True:
        candidate = parent / f"{stem}-{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def known_projects(index: dict) -> set[str]:
    return {p["name"] if isinstance(p, dict) else p for p in index.get("projects") or []}


def invented_folder(original: str, para: str, project: str | None,
                    area: str | None, index: dict) -> str | None:
    """Why the note would go to a project or area the model made up, else ``None``.

    The model may only file into an existing project or area (one folder under
    ``Projects/`` or ``Areas/``); without this check an invented name would
    silently create a new folder. A project or area the user declared in the
    note's own frontmatter is their decision and is always allowed.
    """
    inner, _ = split_frontmatter(original)
    declared = parse_frontmatter(inner)[1] if inner else {}
    if (para == "Projects" and project and project not in known_projects(index)
            and project != declared.get("project")):
        return f"model chose unknown project {project!r}"
    if (para == "Areas" and area and area not in (index.get("areas") or [])
            and area != declared.get("area")):
        return f"model chose unknown area {area!r}"
    return None
