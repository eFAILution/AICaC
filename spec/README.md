# AICaC Specification

Machine-readable JSON Schemas for the `.ai/` directory convention, versioned by spec level.

## Layout

```
spec/
└── v2/   # 2.x schemas, for both 2.0 and 2.1
```

## Versions

### v2.1 (current)

**One file per decision.** A decision can live in `.ai/decisions/<ID>.yaml` as
well as in `decisions.yaml`. The file has the same shape as `decisions.yaml`,
with one entry, and the id is the file name:

```yaml
# .ai/decisions/ADR-42.yaml
version: '2.1'
decisions:
  ADR-42:
    title: Use Redis for sessions
    status: accepted
    context: Sessions have to survive a restart and be shared between servers.
    decision: Keep them in Redis with a one hour expiry.
```

- Use either place or both. An id can only be in one of them.
- Two branches that each add a decision no longer edit the same file.
- `index.yaml` points at the folder and doesn't list the files, so a new
  decision never makes it out of date.
- `rationale` can be a short paragraph as well as a list.

**Read one entry, not the whole file.** `aicac list decisions` prints one line
per decision and `aicac show ADR-42` prints one entry. Without the command,
search for the id and read from there. `show` works for errors, workflows and
components too.

**Moving from 2.0.** Set `version: '2.1'` in `context.yaml`. Until then nothing
changes, and problems in `.ai/decisions/` are only warnings. `aicac split` does
the move for you: it gives every decision its own file and removes
`decisions.yaml`. It tries the move on a copy first, and changes nothing if a
decision would differ or the result would not pass. Add `--records-only` to leave `decisions.yaml` alone and only
fix files already in the folder.

### v2.0

Canonical shape for every multi-entry file is a **dict keyed by stable id**:

| File                | Canonical key                       |
|---------------------|-------------------------------------|
| `context.yaml`      | single doc (no keyed list)          |
| `architecture.yaml` | `components.<component_id>`         |
| `workflows.yaml`    | `workflows.<workflow_id>`           |
| `decisions.yaml`    | `decisions.<adr_id>` (e.g. ADR-001) |
| `errors.yaml`       | `errors.<error_id>`                 |
| `index.yaml` (opt.) | auto-generated routing index        |

Rationale: direct lookup by id is token-cheap, stable refs survive reorderings,
merge conflicts stay local to one entry, and cross-references (e.g.
`workflow.touches_components: [api, db]`) can be validated.

### v1.x (legacy)

v1.x permitted list forms (`components: [- name: api, ...]`,
`decisions: [- id: ADR-001, ...]`). The v2.0 validator accepts both and warns
when it sees the list form.

## Migration from v1.x → v2.0

The validator emits `DEPRECATION` warnings when it sees v1.x shapes. To migrate,
run the migration helper:

```bash
aicac migrate
```

Concretely, migration is mechanical:

```yaml
# v1.x
components:
  - name: api
    purpose: "HTTP handlers"
    depends_on: [services]

# v2.0
components:
  api:
    purpose: "HTTP handlers"
    depends_on: [services]
```

## Schema validation

[How to get the `aicac` command](../README.md#use-aicac-in-your-project).

```bash
aicac check
```

Validator checks, in order:
1. Required files present
2. JSON Schema conformance for each present canonical file, including optional `index.yaml`
3. Cross-reference integrity (components referenced by workflows/decisions must exist)
4. Content-quality heuristics (no all-TODO files, minimum populated entries)

Schema errors identify leaf paths from the structurally closest `oneOf`/`anyOf`
branch. If two shapes remain equally plausible, the validator keeps the parent
combinator error instead of prescribing an arbitrary representation.

## New in v2.0

- **`summary` fields** — an optional one-line summary per file enables routers
  (and the auto-generated `index.yaml`) to pick the right file without loading
  everything.
- **`index.yaml`** — auto-generated, token-cheap. Lists ids available in each
  file plus a routing table. Regenerate with the adoption action.
- **`touches_components` / `affects_components` / `external_dependencies`** —
  cross-reference fields enforced by the validator.
- **Enumerated `project.type`** — closed set (`rest-api`, `cli`, `library`, …)
  with `other` escape.

## Backward compatibility

v2.0 validator accepts v1.x files and warns. Bootstrap generates v2.1 by
default. `common_commands` remains accepted as an alias for `common_tasks` with
deprecation warning; it will be removed in v3.0.
