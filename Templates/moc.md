<%*
const title = await tp.system.prompt("MOC title?")
const theme = await tp.system.prompt("Theme (lowercase, hyphen-separated)?")
await tp.file.rename(title + " MOC")
_%>
---
type: moc
theme: <% theme %>
created: <% tp.date.now("YYYY-MM-DD") %>
---
# <% title %> — Map of Content

> [!info] Navigation map for the **<% title %>** theme.
> The lists below populate automatically from each note's metadata.
> There is nothing to maintain by hand. Requires the **Dataview** plugin.

## Primary notes
Notes whose `domain` **is** this theme — the reference material *about* it.

```dataview
LIST
FROM "Projects" OR "Areas" OR "Resources" OR "Archive"
WHERE domain = this.theme
SORT date DESC
```

## Related notes
Notes that merely *touch* this theme through their `tags`.

```dataview
LIST
FROM "Projects" OR "Areas" OR "Resources" OR "Archive"
WHERE contains(tags, this.theme) AND domain != this.theme
SORT date DESC
```

---

