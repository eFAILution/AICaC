# Update `.ai/` after a code change

Most changes need nothing. Check this list:

| You just did this | Update |
|---|---|
| Made a choice that a reasonable person would question later | A new decision |
| Reversed an earlier decision | A new decision. In the old one, set `status: superseded` and `superseded_by`. |
| Fixed an error that took a while to understand | `errors.yaml` |
| Changed a command listed in `context.yaml` or `workflows.yaml` | That entry |
| Renamed or removed something listed in `architecture.yaml` | That entry and the ids that point to it |

Skip refactors, formatting, and anything a reader would see in the code.

1. Find the entry with `aicac list`, then `aicac show <id>`. Don't read the whole file.
2. Make the smallest change that makes it true again.
3. If `.ai/decisions/` exists, add a new decision there as `<ID>.yaml`. Copy the shape of a file already in it.
4. Run `aicac index` if the project has a generated `index.yaml`, then `aicac check`.
5. Put the change in the same commit as the code.

A new decision needs `title`, `status`, `context` and `decision`. Add `alternatives_considered` with the reason each one lost, because that is what people look for later. Follow the project's own way of picking ids.
