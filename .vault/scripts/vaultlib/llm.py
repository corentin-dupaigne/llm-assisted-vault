"""The Claude call: request building, structured output, and coercion of the
model's decision into the vault's label conventions."""

from __future__ import annotations

import json
import os
import re
import sys

from anthropic import Anthropic

from . import paths
from .schema import SCHEMA

# Overridable for experiments (e.g. `VAULT_MODEL=claude-haiku-4-5`); see
# `.vault/scripts/eval.py` to measure a model against the vault history first.
MODEL = os.environ.get("VAULT_MODEL") or "claude-sonnet-4-6"

MAX_TOKENS = 1024

# Structured output is forced via tool use: the model must call `file_note`, and
# its `input` is returned already parsed and conforming to this schema. This is
# model-agnostic (works on models that reject assistant prefill, e.g. sonnet 4.6)
# and removes any chance of prose, ```json fences, or unparseable text.
CLASSIFY_TOOL = {
    "name": "file_note",
    "description": (
        "Record the PARA classification and enrichment decision for the note. "
        "Provide every field when status is 'filed'; provide only status and "
        "reason when status is 'unfileable'."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "status": {"type": "string", "enum": ["filed", "unfileable"]},
            "reason": {"type": "string", "description": "Short justification."},
            "target_path": {
                "type": "string",
                "description": "Full destination path including a readable "
                               "filename (the note's title, with spaces), e.g. "
                               "'Resources/Contains Duplicate.md'.",
            },
            "domain": {
                "type": "string",
                "description": "Single primary subject, lowercase hyphen-separated.",
            },
            "tags": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Secondary subjects, lowercase hyphen-separated.",
            },
            "para": {"type": "string", "enum": SCHEMA["properties"]["para"]["enum"]},
            "project": {
                "type": ["string", "null"],
                "description": "Project name when para is 'Projects', otherwise null.",
            },
            "area": {
                "type": ["string", "null"],
                "description": "Area name when para is 'Areas' and one of the listed "
                               "areas fits, otherwise null.",
            },
            "wikilinks": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Links to relevant existing notes, built from each "
                               "note's title (which is its filename), e.g. "
                               "'[[Contains Duplicate]]'. Use the exact title as "
                               "it appears in the index.",
            },
        },
        "required": ["status", "reason"],
        "additionalProperties": False,
    },
}

# Models that reject a forced tool call (`tool_choice` `tool`/`any` is a 400).
# For them `file_note` is offered with `tool_choice: auto` and a strict schema,
# the prompt asks for the call, and a reply without one is retried once. They
# think by default, so they run at `low` effort with room for that thinking, and
# opt into server-side fallback on a policy decline.
AUTO_TOOL_MODELS = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-1")

AUTO_TOOL_MAX_TOKENS = 8000

FALLBACK_BETA = "server-side-fallback-2026-07-01"


def forces_tool_call(model: str) -> bool:
    return not model.startswith(AUTO_TOOL_MODELS)


def render_index_for_prompt(index: dict) -> str:
    """Render the index as the compact text the model actually needs.

    The model uses the index for two things only: the project/domain/tag
    vocabulary (to classify) and the existing note titles (to pick wikilinks).
    Per-note `path`, `date`, `para` and the repeated JSON keys carry nothing the
    model uses — the code rebuilds the path and resolves links from titles — so
    notes are listed as titles grouped by domain and location, e.g.::

        leetcode @ Projects/neetcode-150: Two Sum | Valid Anagram

    The location keeps the placement precedent ("notes like this went to that
    project") for a few characters per group.
    """
    projects = [p["name"] if isinstance(p, dict) else p
                for p in index.get("projects") or []]
    areas = index.get("areas") or []
    groups: dict[tuple[str, str], list[str]] = {}
    for note in index.get("notes", []):
        project, area = note.get("project"), note.get("area")
        location = (f"Projects/{project}" if project
                    else f"Areas/{area}" if area else (note.get("para") or "?"))
        key = (note.get("domain") or "(no domain)", location)
        groups.setdefault(key, []).append(note.get("title") or "")

    lines = [
        "Active projects: " + (", ".join(projects) or "(none)"),
        "Areas: " + (", ".join(areas) or "(none — Areas notes go to the Areas/ root)"),
        "Domains in use: " + (", ".join(index.get("domains") or []) or "(none)"),
        "Tags in use: " + (", ".join(index.get("tags") or []) or "(none)"),
        "",
        "Existing notes as `domain @ location: title | title | ...`:",
    ]
    lines += [f"{domain} @ {location}: " + " | ".join(titles)
              for (domain, location), titles in groups.items()]
    if not groups:
        lines.append("(no notes yet)")
    return "\n".join(lines)


def build_classification_request(system_prompt: str, content: str, index: dict,
                                 model: str = MODEL,
                                 location: str | None = None) -> dict:
    """The `messages.create` arguments for classifying one note.

    ``location`` is set for a note the user already filed by hand: the model is
    told the placement is decided and only enriches it.
    """
    placed = (
        "## Location\n\n"
        f"The user already filed this note at `{location}`. Do not reclassify "
        "it: set `para`, `project` and `area` to match this location, use "
        "`status: filed`, and provide the domain, tags and wikilinks. Never "
        "link the note to itself.\n\n"
    ) if location else ""
    user_message = (
        "## Note content\n\n"
        f"{content}\n\n"
        f"{placed}"
        "## Vault index\n\n"
        f"{render_index_for_prompt(index)}"
    )
    request = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": system_prompt,
        "tools": [CLASSIFY_TOOL],
        "tool_choice": {"type": "tool", "name": CLASSIFY_TOOL["name"]},
        "messages": [{"role": "user", "content": user_message}],
    }
    if not forces_tool_call(model):
        request.update(
            max_tokens=AUTO_TOOL_MAX_TOKENS,
            tools=[{**CLASSIFY_TOOL, "strict": True}],
            tool_choice={"type": "auto"},
            output_config={"effort": "low"},
            betas=[FALLBACK_BETA],
            extra_body={"fallbacks": "default"},
        )
    return request


def send_request(client: Anthropic, request: dict):
    """Send through the beta endpoint when the request carries beta flags."""
    if "betas" in request:
        return client.beta.messages.create(**request)
    return client.messages.create(**request)


def tool_call_input(response) -> dict | None:
    """The `file_note` input of a response, or ``None`` if it made no call.
    Blocks are matched by type, so leading `thinking` blocks are skipped."""
    for block in response.content:
        if getattr(block, "type", None) == "tool_use" and block.name == CLASSIFY_TOOL["name"]:
            return dict(block.input)
    return None


def run_classification(client: Anthropic, request: dict) -> tuple[dict, list]:
    """Send the request and return ``(raw decision, responses)``.

    A policy decline (`stop_reason == "refusal"`) leaves the note unfileable
    with the category as reason. In `auto` tool mode a reply without the tool
    call is retried once. All responses are returned so callers can account
    for usage.
    """
    responses = []
    attempts = 1 if request["tool_choice"]["type"] == "tool" else 2
    for _ in range(attempts):
        response = send_request(client, request)
        responses.append(response)
        if getattr(response, "stop_reason", None) == "refusal":
            details = getattr(response, "stop_details", None)
            category = getattr(details, "category", None) or "unspecified"
            return ({"status": "unfileable",
                     "reason": f"model declined the note (refusal: {category})"}, responses)
        decision = tool_call_input(response)
        if decision is not None:
            return decision, responses

    print("  ! Model returned no tool_use decision.", file=sys.stderr)
    return ({"status": "unfileable",
             "reason": "Model did not return a structured classification decision."},
            responses)


def _as_str_list(value) -> list[str]:
    """Coerce a model-supplied list field to a list of non-empty strings. The
    tool schema is not strictly enforced, and a model may answer ``"devops"``
    or ``"[a, b]"`` where a list is expected — which would otherwise be iterated
    character by character (``tags: [d, e, v, o, p, s]``)."""
    if isinstance(value, str):
        value = value.strip().strip("[]").split(",")
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _label(value: str) -> str:
    """Force a domain/tag into the naming convention: lowercase, hyphen-separated,
    ``[a-z0-9-]`` only (drops stray brackets/quotes a model may leave)."""
    value = re.sub(r"[\s_]+", "-", value.strip().lower())
    value = re.sub(r"[^a-z0-9-]", "", value)
    return re.sub(r"-{2,}", "-", value).strip("-")


def normalize_decision(decision: dict) -> dict:
    """Return the decision with its fields coerced to the expected shapes:
    list fields as lists of strings, domain and tags as convention labels."""
    decision = dict(decision)
    if "wikilinks" in decision:
        decision["wikilinks"] = _as_str_list(decision["wikilinks"])
    if "tags" in decision:
        tags = [_label(t) for t in _as_str_list(decision["tags"])]
        decision["tags"] = list(dict.fromkeys(t for t in tags if t))
    if isinstance(decision.get("domain"), str):
        decision["domain"] = _label(decision["domain"]) or None
    return decision


def label_key(label: str) -> str:
    """Spelling-insensitive key for spotting near-duplicate labels: hyphens are
    ignored and each word loses its trailing ``s`` (``arrays-hashing``,
    ``array-hashing`` and ``arrayhashing`` share a key; so do ``dev-ops`` and
    ``devops``)."""
    return "".join(word.rstrip("s") for word in label.split("-"))


def load_aliases() -> dict[str, str]:
    if not paths.ALIASES_PATH.is_file():
        return {}
    with paths.ALIASES_PATH.open(encoding="utf-8") as fh:
        return {_label(k): _label(v) for k, v in json.load(fh).items()}


def canonicalize_labels(decision: dict, index: dict,
                        aliases: dict[str, str] | None = None) -> dict:
    """Keep the model's domain and tags inside the vault's existing vocabulary.

    Applied after ``normalize_decision``, in this order: an alias from
    ``aliases.json`` wins; otherwise a label that is a near-duplicate of one
    already in use (see ``label_key``) is rewritten to the existing spelling (or
    that spelling's alias) — a domain prefers existing domains, a tag existing
    tags; then tags are
    de-duplicated and the domain is removed from them (a note's domain is never
    also its tag). Only the model's values pass through here; a note's own
    frontmatter is kept verbatim by ``merge_frontmatter``.
    """
    aliases = load_aliases() if aliases is None else aliases
    domains = index.get("domains") or []
    tags = index.get("tags") or []

    def canonical(label: str, first: list[str], second: list[str]) -> str:
        if label in aliases:
            return aliases[label]
        key = label_key(label)
        for existing in [*first, *second]:
            if label_key(existing) == key:
                return aliases.get(existing, existing)  # never snap back to an alias
        return label

    decision = dict(decision)
    domain = decision.get("domain")
    if domain:
        decision["domain"] = domain = canonical(domain, domains, tags)
    if "tags" in decision:
        canon = [canonical(t, tags, domains) for t in decision["tags"]]
        decision["tags"] = [t for t in dict.fromkeys(canon) if t != domain]
    return decision


def classify_note(client: Anthropic, system_prompt: str, content: str,
                  index: dict, location: str | None = None) -> dict:
    """Call Claude and return the normalized decision dict.

    The model is made (forced tool use) or asked (`auto` on models that reject
    forcing) to call `file_note`; its already-parsed `input` is the decision. If
    no tool call comes back, or the model declines, the note is unfileable.
    """
    request = build_classification_request(system_prompt, content, index,
                                           location=location)
    decision, _ = run_classification(client, request)
    return canonicalize_labels(normalize_decision(decision), index)
