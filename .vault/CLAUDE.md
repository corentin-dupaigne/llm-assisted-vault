# CLAUDE.md

Guidance for working in this repository, and the single reference for how the
vault's automation works. The root `README.md` only covers setup and a quick
start; anything about behaviour belongs here.

## Project purpose

This repo is an **LLM-assisted personal knowledge management vault**. The user
captures Markdown notes into `Inbox/` with zero filing decisions. On a push to
`main` or `my-notes` that touches the notes, templates or machinery, a GitHub
Actions workflow runs the offline checks, then `.vault/scripts/process_inbox.py`,
which uses the Claude API to classify each note according to the **PARA method**,
enrich it with metadata and wikilinks, move it to its destination, and record the
result in `.vault/vault.index.json`. The whole run is committed back to the repo.

## Core principles

- **Frictionless capture** — the user drops raw notes in `Inbox/` and makes no
  filing decision at capture time.
- **Immutability of filed notes** — once a note leaves the Inbox it is never
  automatically moved or modified again. A note the user files by hand is
  never moved either, and is touched at most once: to add the metadata and
  links it lacks (see *Notes filed by hand*). The one recurring edit is
  keeping a note's `para`/`project`/`area` in step with its folder (see
  *Placement fields follow the folder*).
- **Full traceability** — every automated action is a distinct, identifiable
  commit (prefix `chore(llm):`) and is therefore reversible.
- **Portability** — notes are plain Markdown with universal YAML frontmatter,
  readable outside any specific tool.
- **Controlled cost** — if nothing needs filing or enriching, no API call is made.

## Repository structure

The vault **root** holds only the user's PARA folders; all machinery lives in a
hidden `.vault/` directory so the vault stays clean and tool-portable.

| Path                          | Role                                                      |
|-------------------------------|-----------------------------------------------------------|
| `Inbox/`                      | Drop zone — the single entry point for new notes.         |
| `Projects/`                   | Active work; one subfolder per active project at runtime. |
| `Areas/`                      | Ongoing responsibilities; optionally one subfolder per area. |
| `Resources/`                  | Reference material and general knowledge (flat).          |
| `Archive/`                    | Inactive or completed items (flat).                       |
| `Atlas/`                      | Maps of Content (MOCs); yours, plus ones the bot creates.  |
| `Templates/`                  | Note templates; read (never written) to render MOCs.      |
| `Attachments/`                | Binary files and media; never touched by automation.      |
| `.vault/`                     | All non-vault machinery (hidden from the vault view).     |
| `.vault/prompts/system.md`    | System prompt sent to Claude for classification.          |
| `.vault/scripts/process_inbox.py` | Entry point: `main`, `--dry-run`, `--no-commit`.      |
| `.vault/scripts/vaultlib/`    | The pipeline, one module per concern: `paths`, `schema`, `notes` (frontmatter, titles, links), `index` (index, state, reconciliation), `placement`, `llm`, `filing`, `enrich`, `mocs`, `gitops`. Paths are read as `paths.NAME` at call time, so tests and dry runs redirect them in one place. |
| `.vault/scripts/vault_lint.py` | Read-only convention report (see *Convention report*).   |
| `.vault/scripts/eval.py`      | Replays past filing decisions through a model (see *Evaluating*). |
| `.vault/tests/`               | End-to-end test suite (see Tests below).                  |
| `.vault/vault.index.json`     | The vault's source of truth (see schema below).           |
| `.vault/unfileable.json`      | Content hashes of Inbox notes left unfileable (see below). |
| `.vault/schema/frontmatter.schema.json` | The frontmatter schema, read by the pipeline and the lint. |
| `.vault/aliases.json`         | Canonical spellings for domains/tags (see Naming conventions). |
| `.vault/pyproject.toml`, `.vault/uv.lock` | Python deps (runtime + `dev` group), locked with uv. |
| `.vault/.env`                 | Local `ANTHROPIC_API_KEY` (gitignored).                   |
| `.github/workflows/process_inbox.yml` | `checks` job (offline tests, ruff, mypy, convention report), then the pipeline; on push to `main`/`my-notes`. |

`.github/` and `.gitignore` stay at the repo root by necessity: GitHub only
reads workflows from `.github/workflows/` at the root, and `.gitignore` must
govern the whole tree. The script derives both roots from its own location —
`VAULT_DIR` (`.vault/`) for the machinery and index, `REPO_ROOT` (its parent)
for the PARA folders and `.git` — so the two never get confused.

`Resources/` and `Archive/` are flat. `Projects/` gets one subfolder per active
project, and `Areas/` may get one subfolder per area of responsibility
(`Areas/health/`, `Areas/finances/`); notes that fit no area sit at its root. Empty folders are kept
in git with a `.gitkeep` file.

## Absolute rules

The automation must **never**:

- Move any file outside of `Inbox/`.
- Modify a file outside of `Inbox/`, with two exceptions: a note filed by hand
  that has no `domain` gets its missing frontmatter fields and a `## Links`
  section added, once (*Notes filed by hand*); and a filed note whose
  `para`/`project`/`area` disagree with its folder has those lines corrected
  (*Placement fields follow the folder*).
- Modify or delete anything in `Atlas/`. The automation may only *create* a
  new MOC there (*Automatic MOCs*).
- Touch `Templates/` (read only, to render MOCs) or `Attachments/`.
- Delete any file, or merge notes.
- Create links from existing notes toward the new note (links only ever flow
  **from** the new note **to** existing ones).
- Overwrite an already-filed note (immutability — a suffix is added on collision).
- Make an API call when nothing needs filing or enriching, for an empty note,
  or for a note unchanged since a previous run found it unfileable.

If classification confidence is insufficient, the note is returned as
`unfileable` and **left untouched in `Inbox/`** rather than placed approximately.

## PARA filing hierarchy

Applied strictly in order; stop at the first match:

1. Tied to an **active project** listed in the index → `Projects/<project-name>/`
2. **Ongoing responsibility** without a deadline → `Areas/`
3. **Reference** material or general knowledge → `Resources/`
4. **Inactive or completed** → `Archive/`

Active projects are **auto-detected** at the start of each run by listing the
immediate subfolders of `Projects/`; the result replaces the `projects` array in
the index (the folder listing is authoritative). The user creates a project
simply by making a folder under `Projects/`. The LLM only files into a project
that already exists in the index; this is enforced in code
(`invented_folder`): a project name the model made up is rejected and
the note stays in the Inbox. A project the user declares in the note's own
frontmatter is always allowed.

**Areas work the same way.** The subfolders of `Areas/` are detected into the
index's `areas` list (written only once an area folder exists). The user
creates an area by making a folder (with a `.gitkeep` until it holds a note).
For an `Areas` note the model sets `area` to a listed area, which files it
under `Areas/<area>/` and adds `area: <name>` to its frontmatter, or leaves it
`null` to file at the `Areas/` root. An area the model invents is rejected; an
`area:` the user declares in the note is always allowed.

### Capture-time placement override (deterministic escape hatch)

The hierarchy is an LLM judgment call, so it is *non-deterministic* — the same
note could classify differently on different runs, and the model's notion of
"tied to an active project" is broad enough to pull durable reference material
into a project just because a related project is active (e.g. Kubernetes
PV/PVC concept notes vacuumed into a `cka` exam-prep project).

To take back control without re-prompting, the user may **declare placement in
the captured note's own frontmatter**. It is opt-in (only reach for it when you
disagree with the classifier) so frictionless capture is preserved:

```yaml
---
para: Resources        # I decide: durable reference, not project work
---
```

`reconcile_placement` then lets the note's own `para`/`project` win over the
model's choice for the **physical destination, the written frontmatter, and the
index entry** — all three stay consistent. Rules:

- An explicit, valid `para` in the note overrides the model's.
- Rerouting to a *different* root than the model picked **drops** the model's
  project and area association — only `Projects` carries a project and only
  `Areas` an area. An explicit `project` or `area` in the note also wins.
- `para: Projects` with no resolvable project is incoherent → the note is
  **rejected and left in the Inbox** rather than filed approximately.

The LLM is still called for enrichment (domain, tags, wikilinks); only the
placement decision is taken over. The model keeps the destination only when the
note declares no override. This also closes a latent inconsistency: previously a
note could declare `para: Resources` in its frontmatter (which `merge_frontmatter`
keeps verbatim) yet be filed into `Projects/<x>/` by the model, leaving the
file's location at odds with its own metadata.

## `vault.index.json` schema

The index is the LLM's **only** source of truth about the vault's contents.

```json
{
  "projects": [],
  "domains": [],
  "tags": [],
  "notes": []
}
```

- `projects` — active projects, **auto-detected** from the subfolders of
  `Projects/` at the start of every run (the folder listing is authoritative).
- `areas` — areas of responsibility, auto-detected the same way from the
  subfolders of `Areas/` (absent while there are none). Index entries of notes
  in an area subfolder carry an `area` field.
- `domains` — canonical list of all domains in use.
- `tags` — canonical list of all tags in use.
- `notes` — one entry per filed note:

```json
{
  "title": "Note Title",
  "path": "Resources/Note Title.md",
  "domain": "kubernetes",
  "tags": ["k3s", "devops"],
  "para": "Resources",
  "project": null,
  "date": "2026-06-04"
}
```

After each run, the new note is appended to `notes`, and any genuinely new
domains/tags are added to their lists (reusing existing equivalents otherwise).

### Verifying the index against the vault (reconciliation)

The filing pipeline only ever writes the index entry for the note it just filed,
so a note edited *after* it was filed — its frontmatter, its title — would leave
the index permanently stale. To keep `vault.index.json` the true source of truth,
`reconcile_index` runs at the start of **every** push (right after `sync_projects`
and **before** any filing), regardless of whether the Inbox holds notes — and it
makes no API call, so it stays within the cost guard.

It rebuilds the index from the notes actually on disk across the four PARA roots:

- Every indexed note is **refreshed** from its file. `domain`, `tags` and `date`
  are re-read from the note's frontmatter and `title` is the filename, while
  `para`/`project` are derived from the file's **location** (so a hand-moved note
  self-corrects). A note's existing `date` is kept if the file has none, so a
  hand-written note without a date does not churn the index.
- An indexed note whose file is **gone** is dropped.
- A note found on disk but **never indexed** (created or moved in by hand) is
  added, in a stable sorted order.
- `domains` and `tags` are recomputed as the values **in use** by the surviving
  notes: existing entries keep their order (diff-friendly), newly seen values are
  appended, and values no note uses any more are pruned.

The pass is order-stable and a no-op when the index already matches disk, so a
fully in-sync vault pushes nothing. When the Inbox is empty but a reconciliation
did change the index, the run commits it as `chore(llm): reconcile vault index`.

### Placement fields follow the folder

The folder is authoritative for placement, and the index already follows it.
So that a note moved by hand does not keep stale fields, every run first
rewrites a filed note's `para`, `project` and `area` lines when they disagree
with its location (`sync_placement_frontmatter`, no API call):

- `para` is the PARA root; `project` is the project folder or `null`; `area`
  is present only for a note in an area subfolder (added or removed).
- Only these lines change, in place; every other line and the body are left
  byte-for-byte.
- Only notes whose frontmatter already has `para` are concerned, and
  `llm: skip` opts a note out.

Commit line: `sync <path> frontmatter with its folder`.

## Frontmatter schema

Injected at the very top of every filed note, before existing content:

```yaml
---
domain: <single primary subject>
tags: [secondary-tag-1, secondary-tag-2]
date: <YYYY-MM-DD>
para: <Projects | Areas | Resources | Archive>
project: <project name or null>
---
```

A note filed into an area subfolder also gets `area: <area name>`; no other
note carries the field.

The schema is defined once, in `.vault/schema/frontmatter.schema.json` (JSON
Schema): the mandatory fields, the PARA roots, the label format. The pipeline
(`MANDATORY_FIELDS`, `ALLOWED_PARA_ROOTS`, the `file_note` tool's `para` enum,
`LABEL_RE`) and the lint read it from there; change it there only.

**One date field.** `date` is the processing date, unless the note already
carries `created` (as templated notes do): then `date` takes that value, so the
two never disagree. `created` itself is kept verbatim.

### Reading notes

Every note is read through `read_note`, which strips a UTF-8 BOM and
normalises CRLF/CR line endings to LF. Without it, a note written on Windows
or by some mobile editors would not have its frontmatter detected: a second
block would be stacked on top and mdformat would turn the original into a
rule plus a `## key: value` heading.

Existing frontmatter is read with PyYAML (`yaml.safe_load`), so quoted
values (`domain: "go"`), block lists and multi-line values parse correctly;
dates are converted to ISO strings for the index. A block that is not valid
YAML falls back to a lenient line parser. Parsing is read-only — the
original lines are always re-emitted verbatim.

### Merging with existing frontmatter

A captured note may already carry its own frontmatter (e.g. an Obsidian/Dataview
template with fields like `difficulty` or `struggled`). These five mandatory
fields are therefore **merged**, not prepended, by `merge_frontmatter`:

- An existing field — **mandatory or not** — is kept **verbatim** and never
  overridden. If the note already defines `tags: []`, that value stays, even
  though the model proposed tags.
- Every **missing** mandatory field is added.
- The result is always a **single** `---` block (the old behaviour stacked a
  second block on top of the existing one).

The index entry mirrors each note's *effective* metadata: for any mandatory
field the note already defined, the existing value wins over the model's.

If wikilinks were identified, a `## Links` section is appended at the very end
of the note:

```markdown
## Links

- [[Existing Note Title]]
```

## Filenames are the readable title

A filed note's filename **is** its human-readable title (`ArgoCD Helm Install No
CRDs.md`), not a slug. Obsidian is built around filename-as-title, so this keeps
every native surface — the file explorer, quick-switcher, graph node labels, and
the Dataview MOCs in `Atlas/` — readable with no extra metadata, and lets a
wikilink resolve as the bare `[[Note Title]]` (Obsidian resolves by basename, and
the basename is the title). The filename is derived in code by
`title_to_filename`, which is a *light* sanitisation — not slugging: it keeps
spaces and capitalisation and only strips/replaces the characters that are
illegal in a filename or that break wikilinks (`: ? * " < > | # ^ [ ]`, and `/`,
`\` → `-`). So `TCP/IP` is filed as `TCP-IP.md` while its index `title` keeps the
exact `TCP/IP`. The title itself is the note's **Inbox filename** — the readable
name you give the capture; the note body (including any heading) is never
inspected.

The model is instructed (system prompt + `file_note` schema) to build each link
as a bare `[[Note Title]]` using the title verbatim from the index.
`resolve_wikilinks` is a code-side safety net over that contract: it matches each
proposed link against the indexed notes by **title or basename**, re-emits it as
the canonical basename (so it always resolves), de-duplicates, and **drops** any
link matching no indexed note — so a hallucinated link can never be written
broken.

## Markdown formatting

Before a filed note is written, its Markdown **body** (the captured content plus
the generated `## Links` section) is normalized with `mdformat`. The `wikilink`
extension keeps `[[Obsidian links]]` intact — without it mdformat escapes the
brackets. The YAML frontmatter is built canonically and reattached verbatim, so
formatting never rewrites `project: null` or reorders keys. Unfileable notes are
left untouched in `Inbox/` and are not formatted.

## Naming conventions

- `domain` and `tags` are always **lowercase and hyphen-separated**
  (`machine-learning`, `personal-finance`). Before creating a new domain or tag,
  reuse a close existing equivalent from the index to avoid near-duplicates
  (`devops` / `dev-ops` / `DevOps`).
- A note has **exactly one** `domain` and **zero or more** `tags`. The `domain`
  is the single subject the note is centrally about; `tags` are secondary
  subjects it merely touches on. This gives two levels of navigation: notes
  *about* a subject (by domain) and notes that *mention* it (by tag), which
  is how each MOC splits its *Primary* and *Related* lists.

These are enforced in code on the **model's** labels (`canonicalize_labels`,
after `normalize_decision`), never on a note's own frontmatter:

1. **Aliases** — `.vault/aliases.json` maps a variant to its canonical label
   (`{"array-hashing": "arrays-hashing"}`). Edit it to settle a spelling for good.
2. **Near-duplicates snap to the existing spelling** — labels that differ only by
   hyphens or a plural `s` per word (`label_key`: `dev-ops` = `devops`,
   `array-hashing` = `arrays-hashing`) become the label already in use (or its
   alias). A domain prefers existing domains, a tag existing tags.
3. **A domain is never also a tag** — it is removed from the tags.

Semantic drift (a new `algorithms` domain next to `leetcode`) is not a spelling
problem and is left to the prompt and the alias file. Drift already in filed
notes is never rewritten; list it with the read-only lint (*Convention report*).

## Convention report

`.vault/scripts/vault_lint.py` reads the filed notes and the templates and
reports what breaks the conventions; it never changes a file and makes no API
call. CI runs it as a report: its findings show in the `checks` job log but
never block filing.

```bash
uv run --project .vault python .vault/scripts/vault_lint.py   # exits 1 if it reports anything
```

| Section | What it reports |
|---|---|
| `schema` | Missing mandatory fields, an unknown `para` |
| `placement` | `para`/`project`/`area` that disagree with the folder |
| `structure` | A second frontmatter block; a `## key: value` heading leaked from frontmatter |
| `labels` | Near-duplicate spellings, a domain also used as a tag, labels not in lowercase-hyphen form |
| `templates` | Fixed template frontmatter that would break the schema (a tag that is a domain, both `date` and `created`); MOC templates are skipped |
| `titles` | Generic filenames (`Untitled`, `notes`, `overview`, ...) |

Notes with `llm: skip` are only checked for title and structure.

## Notes filed by hand

A note put straight into `Projects/`, `Areas/` or `Resources/` (not through the
Inbox) is enriched where it is. The trigger is missing metadata, not a new
file: a note with content and no `domain` in its frontmatter
(`find_unenriched`). Once enriched it has a domain, so it is never selected
again. `Archive/` is skipped, and `llm: skip` in a note's frontmatter opts it
out.

- **The folder is the user's decision.** The note is never moved; `para`,
  `project` and `area` come from its location (`placement_of`). The model is
  told the location and only supplies domain, tags and links. If it would
  have filed the note elsewhere, that is noted in the commit message
  (`— model would have filed it under ...`), nothing more.
- **Minimal change.** Only missing frontmatter fields are added (existing ones
  are kept verbatim, as for Inbox notes) and a `## Links` section is appended
  unless the note already has one. The body is otherwise left byte-for-byte as
  written — no `mdformat` — and the note never links to itself.
- **Same cost guards as the Inbox.** Unfileable answers are cached by content
  hash (key: the note's path), API errors are isolated, and at most
  `VAULT_ENRICH_MAX_PER_RUN` (default 20) notes are enriched per run; the rest
  follow on later pushes.
- **Conflict risk.** The bot commits a change to a note the user may still be
  editing; pull before editing (e.g. Obsidian Git's pull on startup) to avoid
  a merge conflict.

Commit line: `enrich <path> in place[ — model would have filed it under X]`.

## Automatic MOCs

After filing and enriching, every domain used by at least `VAULT_MOC_MIN_NOTES`
notes (default 5) that has no MOC in `Atlas/` — matched by the MOC's `theme`
frontmatter — gets one, with no API call (`create_mocs`). It is rendered from
`Templates/moc.md`: Templater (`<% title %>`, `<% theme %>`,
`<% tp.date.now(...) %>`, prompt block dropped) and core-template
(`{{title}}`, `{{date}}`) placeholders are filled in and `theme:` is set to the
domain; a built-in layout is used if the template is missing. The file is
`Atlas/<Domain Title> MOC.md`.

Only new files are created; an existing MOC is never modified. Each generated
theme is recorded in the index's `generated_mocs` list, so a MOC the user
deletes is not recreated. Commit line: `create MOC <path>`.

## Commit convention

All automated commits use the prefix **`chore(llm):`**.

- Single filed note: `chore(llm): organize <filename> → <target_path>`
- Single unfileable note: `chore(llm): unfileable <filename> — <reason>`
- Multiple notes: one commit summarizing all outcomes (`process N inbox notes`,
  or `N vault updates` when it includes enrichments or MOCs).
- A decision refused by the code-side checks is reported as
  `unfileable <filename> — rejected: <specific cause>` (e.g. `model omitted
  domain`, `inconsistent placement (...)`).
- A note whose API call failed: `error <filename> — API error: ...`.

## Skipping and failure handling

- **Empty notes** (nothing but whitespace after the frontmatter) are skipped
  with no API call and stay in the Inbox.
- **Unfileable notes are not re-sent.** When a note is unfileable (by the
  model or rejected by the checks), its SHA-256 is stored in
  `.vault/unfileable.json`. Later runs skip it while its content is unchanged;
  editing the note makes it eligible again. Entries for notes that left the
  Inbox are pruned at the start of every run. This file is separate from the
  index, so it is never sent to the model.
- **API errors are isolated per note.** An `anthropic.APIError` on one note
  records an `error` outcome (never cached, so the next push retries it) and
  the run continues. The successful work is committed and pushed, then the
  job exits 1 so the failure is visible.
- **A rejected push is retried once.** If the push is refused (typically
  because the user pushed during the run), the run's commit is rebased onto
  the remote with `git pull --rebase` and pushed again. If that fails too,
  the job exits 1 instead of reporting a green run whose work was lost.

## Run modes

```bash
uv run --project .vault python .vault/scripts/process_inbox.py              # CI: file, commit, push
uv run --project .vault python .vault/scripts/process_inbox.py --no-commit  # file, leave changes unstaged
uv run --project .vault python .vault/scripts/process_inbox.py --dry-run    # report only, write nothing
```

- A commit stages **only the files the run wrote or deleted** (filed notes,
  their Inbox sources, enriched notes, new MOCs, the index and the unfileable
  state), never `git add -A`, so other changes in the working tree stay out of
  `chore(llm):` commits.
- `--dry-run` runs the whole pipeline, model calls included, against a
  temporary copy of the vault and prints the commit message it would make. The
  vault, its index and its state files are left exactly as they were.

## Languages

Notes may be written in **French or English**; the LLM handles both. Domains and
tags are always emitted in English.

## Forcing valid structured output

`classify_note` uses **forced tool use**: a `file_note` tool with a strict
`input_schema` is supplied and `tool_choice` requires it. The model returns a
`tool_use` block whose `input` is already a parsed dict conforming to the schema
— no prose, no ```json fence, and nothing to `json.loads` (so it cannot fail to
parse). It works on models that reject assistant-message prefill (e.g.
`claude-sonnet-4-6`) and on `claude-haiku-4-5`.

Newer models (`AUTO_TOOL_MODELS`: Sonnet 5.5, Opus 5.5, Fable 5.1) reject a
forced `tool_choice` with a 400. For them the request uses `tool_choice: auto`
with `strict: true` on the tool (schema-valid arguments), the system prompt asks
for the `file_note` call, and a reply without the call is retried once
(`run_classification`). These models think by default, so they run at
`effort: low` with `max_tokens` sized for thinking, and opt into server-side
fallback (`fallbacks: "default"`) on a policy decline. A decline that still
comes back (`stop_reason: "refusal"`) leaves the note unfileable with the
category as reason. If no tool call comes back at all, the note is treated as
`unfileable`.

The schema is not strictly enforced, so `normalize_decision` coerces the
answer before it is used: `tags`/`wikilinks` given as a string become lists
(otherwise `"devops"` would be written as `tags: [d, e, v, o, p, s]`), and the
model's `domain` and tags are forced into the naming convention (lowercase,
hyphenated, `[a-z0-9-]` only). Values from the note's own frontmatter are
never touched.

## What the model sees

`render_index_for_prompt` sends a compact text form of the index rather than
the JSON file. The model uses the index for two things only — the
project/domain/tag vocabulary and the existing titles to link to — so per-note
`path`, `date`, `para` and the repeated JSON keys are dropped and titles are
grouped by domain and location:

```
Active projects: cka, cni, neetcode-150
Domains in use: leetcode, golang, kubernetes, ...
Tags in use: hashmap, linked-list, ...

Existing notes as `domain @ location: title | title | ...`:
leetcode @ Projects/neetcode-150: Two Sum | Valid Anagram | ...
golang @ Resources: golang-maps | Go Package Naming Conventions | ...
```

The location keeps the placement precedent. On the vault's history this is
37% fewer input tokens per call (53% at 68 notes), and the saving grows with
the vault. The model is `claude-sonnet-4-6` by default and can be overridden
with the `VAULT_MODEL` environment variable.

## Evaluating a model or prompt change

`.vault/scripts/eval.py` replays every past `organize` decision in the git
history through a model, with the note and index as the pipeline saw them at
the time, and scores the result against where each note lives today
(placement, domain, tags, links). Run it before changing the model, the
prompt or the index format:

```bash
uv run --project .vault python .vault/scripts/eval.py --model claude-haiku-4-5 --rev my-notes
uv run --project .vault python .vault/scripts/eval.py --rescore .vault/benchmarks/<run>  # re-score, no API
```

Each run is written to `.vault/benchmarks/<date>-<model>/` (`cases.jsonl`: every
raw decision; `summary.json`: the scores). The folder is tracked on purpose so
results are never lost; `.vault/benchmarks/README.md` records the comparisons
and decisions made from them. `--rescore` re-applies the current code-side checks to
a saved run for free and writes `*.rescored.*` beside it.

Link scores measure agreement with the links the vault kept (picked by the
previous model), not absolute correctness; compare a candidate against a
control run of the current model rather than against 100%.

## Tests

`.vault/tests/` holds an end-to-end suite that exercises the real pipeline
against the live Claude API on an isolated temporary vault (no git, no touching
the real vault). API tests are skipped automatically when `ANTHROPIC_API_KEY` is
unset; the git-step tests run regardless. Run from the repo root:

```bash
uv sync --project .vault                           # creates .vault/.venv from uv.lock
uv run --project .vault python -m pytest .vault/tests/ -v     # reads the key from .vault/.env
uv run --project .vault python -m pytest .vault/tests/ -v -s  # also stream the live decisions
```

To inspect the notes the model actually produced, pin the throwaway vaults to a
known (gitignored) directory instead of pytest's auto-cleaned temp dir:

```bash
uv run --project .vault python -m pytest .vault/tests/ -s --basetemp=.e2e-output
find .e2e-output -path '*/vault/*' -name '*.md'   # browse the filed notes
```

The key is read from `.vault/.env` (gitignored, never committed). CI passes it
via the `ANTHROPIC_API_KEY` environment variable instead.
