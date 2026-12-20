"""Vault paths. Read as ``paths.NAME`` at call time, so a test or a dry run
can point them elsewhere."""

from __future__ import annotations

from pathlib import Path

# This file lives at `.vault/scripts/vaultlib/`, so `.vault/` (the machinery
# dir) is three levels up and the vault root above it holds the PARA folders
# and `.git`.
VAULT_DIR = Path(__file__).resolve().parent.parent.parent

REPO_ROOT = VAULT_DIR.parent

INBOX_DIR = REPO_ROOT / "Inbox"

PROJECTS_DIR = REPO_ROOT / "Projects"

AREAS_DIR = REPO_ROOT / "Areas"

ATLAS_DIR = REPO_ROOT / "Atlas"

MOC_TEMPLATE_PATH = REPO_ROOT / "Templates" / "moc.md"

INDEX_PATH = VAULT_DIR / "vault.index.json"

# Content hashes of Inbox notes the last run could not file, so an unchanged
# unfileable note is not re-sent to the API on every push (controlled cost).
UNFILEABLE_STATE_PATH = VAULT_DIR / "unfileable.json"

SYSTEM_PROMPT_PATH = VAULT_DIR / "prompts" / "system.md"

# Optional `{"variant": "canonical"}` map applied to the model's domain and tags.
ALIASES_PATH = VAULT_DIR / "aliases.json"

# The frontmatter schema: the one definition of the mandatory fields, the PARA
# roots and the label format, shared with the lint.
SCHEMA_PATH = VAULT_DIR / "schema" / "frontmatter.schema.json"
