# LLM-Assisted Vault

A personal knowledge management vault that **classifies, enriches, and links your
notes for you**. You drop a raw Markdown note into `Inbox/` and push. A GitHub
Actions workflow then calls the Claude API to file the note with the
[PARA method](https://fortelabs.com/blog/para/), add metadata and wikilinks, move
it to the right place, and commit the result back — no manual filing required.

The vault is plain Markdown with universal YAML frontmatter, so it stays readable
and portable in Obsidian, Logseq, a plain editor, or anything else.

```
  You: write a note            GitHub Actions (push to main or my-notes)
  ┌───────────────┐            ┌────────────────────────────────────────┐
  │ Inbox/idea.md │ ──push──▶  │ checks: offline tests, lint, types     │
  └───────────────┘            │ process_inbox.py:                      │
                               │   1. read note + vault index           │
                               │   2. ask Claude to classify (PARA)     │
                               │   3. add frontmatter + wikilinks       │
                               │   4. move note to its destination      │
                               │   5. update .vault/vault.index.json    │
                               │   6. commit & push (chore(llm): …)     │
                               └────────────────────────────────────────┘
                                              │
              ┌───────────────────────────────┴───────────────┐
              ▼                                                ▼
   Resources/idea.md                           (or left in Inbox if unfileable)
```

The vault root holds only your PARA folders (`Inbox/`, `Projects/`, `Areas/`,
`Resources/`, `Archive/`, plus `Atlas/` for maps of content, `Templates/` and
`Attachments/`). All the machinery lives in the hidden `.vault/` directory.

**Full reference:** [`.vault/CLAUDE.md`](.vault/CLAUDE.md): filing rules, the
frontmatter schema, the index, run modes, the convention report, evaluation and
tests.

---

## Setup

1. Add your Anthropic API key as a repository secret; this is all the workflow
   needs:

   ```bash
   gh secret set ANTHROPIC_API_KEY        # paste your key when prompted
   ```

2. (Optional) For local runs, install [uv](https://docs.astral.sh/uv/), sync the
   locked environment and provide the key in `.vault/.env` (gitignored):

   ```bash
   uv sync --project .vault                           # creates .vault/.venv from uv.lock
   echo 'ANTHROPIC_API_KEY=sk-ant-...' > .vault/.env
   ```

---

## Quick start

**Capture a note.** Create a Markdown file in `Inbox/` and push. Its filename is
its title, so name it the way you want to read it:

```bash
printf '# k3s networking\n\nNotes on CNI setup...\n' > "Inbox/k3s networking.md"
git add Inbox && git commit -m "capture: k3s networking" && git push
```

The run files it (e.g. to `Resources/k3s networking.md`) with frontmatter like
this, plus a `## Links` section when related notes exist:

```yaml
---
domain: kubernetes
tags: [k3s, networking]
date: 2026-06-04
para: Resources
project: null
---
```

Notes may be in English or French; metadata is always in English. A note the
model cannot place with confidence stays in `Inbox/`.

**Start a project or an area.** Create the folder (`Projects/website-redesign/`,
`Areas/health/`, with a `.gitkeep` until it holds a note). The next run picks it
up and files matching notes into it.

**Decide the placement yourself.** Either put the note straight into its folder
(the run adds the missing metadata and links in place, without moving it), or
keep it in `Inbox/` with `para:` (and `project:` / `area:`) in its frontmatter.
Move a filed note by hand whenever you like: its `para`/`project`/`area` follow
the folder on the next run. `llm: skip` in a note's frontmatter opts it out.

**Maps of content.** When a domain reaches 5 notes, a MOC is created in `Atlas/`
from `Templates/moc.md`. Delete it and it stays deleted.

---

## Local commands

Run from the repo root:

```bash
uv run --project .vault python .vault/scripts/process_inbox.py --dry-run    # what a run would do; writes nothing
uv run --project .vault python .vault/scripts/process_inbox.py --no-commit  # file without committing
uv run --project .vault python .vault/scripts/vault_lint.py                 # convention report
uv run --project .vault python -m pytest .vault/tests/ -m "not api"         # offline tests
```

Each automated run is a single `chore(llm):` commit holding only the files it
touched, so it can be reviewed and reverted on its own.
