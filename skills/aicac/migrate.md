# Move `.ai/` to a newer spec

Commit first, so the user can see and undo the change.

## From 1.x to 2.0

1.x used lists, like `decisions: [{id: ADR-1}]`, plus `common_commands` and `error_patterns`. 2.0 keys every entry by id.

```bash
aicac migrate --dry-run
aicac migrate
aicac check
```

`migrate` drops comments from the files it rewrites. Look at the diff, and put back any that matter.

## From 2.0 to 2.1

2.1 lets each decision be its own file. A project can stay on 2.0, and nothing breaks. Ask the user before you do this, because it can touch many files.

```bash
aicac split --dry-run
aicac split                   # every decision gets a file, decisions.yaml goes away
aicac split --records-only    # keeps decisions.yaml, fixes files already in .ai/decisions/
aicac check
```

`split` keeps comments. If it isn't sure, it changes nothing and says why. Search the project for scripts and docs that mention `decisions.yaml`, and tell the user what you find.
