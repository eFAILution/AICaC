# Check `.ai/`

```bash
aicac check             # exits 1 if something is wrong
aicac check --strict    # warnings count as problems too
aicac check --json      # for scripts
```

It checks that every file fits its schema, that ids in links exist, and that `index.yaml` is up to date if the project has a generated one. It warns about a file that is mostly `TODO`.

| Message | Fix |
|---|---|
| `is not one of` for `project.type` | Pick a listed value, or `other` with `type_detail` |
| `references unknown` | Fix the id, or add the entry it points to |
| `superseded_by references unknown ADR` | The newer decision is missing or has another id |
| `still the empty template` | Fill in a real entrypoint or command |
| `needs the version and decisions lines around it` | `aicac split --records-only` |
| `must hold one decision, with the id` | Rename the file or the id so they match |
| `index.yaml is out of date` | `aicac index` |
| `deprecated` | `aicac migrate` |

Don't delete an entry or a link to make the check pass. Fix it, or ask the user.
