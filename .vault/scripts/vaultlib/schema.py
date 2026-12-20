"""The frontmatter schema (``.vault/schema/frontmatter.schema.json``) and
the constants derived from it."""

from __future__ import annotations

import json
import re

from . import paths

SCHEMA = json.loads(paths.SCHEMA_PATH.read_text(encoding="utf-8"))

# Destinations the LLM is allowed to file into. Atlas/Templates/Attachments and
# Inbox itself are deliberately excluded — filing there is forbidden.
ALLOWED_PARA_ROOTS: set[str] = set(SCHEMA["properties"]["para"]["enum"])

# The metadata every filed note must carry. Order is the canonical layout used
# when a field has to be added; existing fields keep their own position.
MANDATORY_FIELDS: tuple[str, ...] = tuple(SCHEMA["required"])

# A note's own creation-date field, used for `date` when present.
DATE_FROM_FIELD: str = SCHEMA["x-vault"]["date_from"]

# The domain/tag format: lowercase, hyphen-separated.
LABEL_RE = re.compile(SCHEMA["properties"]["domain"]["pattern"])
