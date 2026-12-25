# AICaC spec

The current version is **2.1**. The JSON Schemas in [`v2/`](v2/) are the exact rules. This page explains them. `aicac check` applies them ([how to get it](../README.md#start)).

## Files

| File | Holds | Needed |
|---|---|---|
| `.ai/context.yaml` | Name, type, entrypoints, commands, spec version | Yes |
| `.ai/decisions.yaml`, `.ai/decisions/<ID>.yaml` | Why things are the way they are | No |
| `.ai/errors.yaml` | Known errors and their fixes | No |
| `.ai/workflows.yaml` | Procedures and exact commands | No |
| `.ai/architecture.yaml` | Components and what they depend on | No |
| `.ai/index.yaml` | Generated list of ids. Don't edit it. | No |

Every file starts with `version`, and can have a `summary` of up to 280 characters. You can add fields the schemas don't mention, except that every key under `decisions` must be an id.

Never put secrets, internal addresses or private names in `.ai/`. It is as public as your code.

## context.yaml

```yaml
version: '2.1'
summary: Task tracker with a REST API.
project:
  name: taskflow
  type: rest-api
  description: Task tracker with a REST API and SQLite storage.
entrypoints:
  main: src/taskflow/main.py
common_tasks:
  test: pytest
```

All of these are required except `summary`. `project.type` is one of `rest-api`, `graphql-api`, `grpc-service`, `cli`, `library`, `web-app`, `mobile-app`, `desktop-app`, `data-pipeline`, `ml-model`, `infrastructure`, `specification`, `monorepo`, `plugin` or `other`. With `other`, say more in `type_detail`. A few fields have a minimum length, such as 10 characters for `description`.

## Files with entries

The other files hold entries keyed by id. Ids stay the same when the text changes, so other entries can point to them.

| File | Key | Each entry needs |
|---|---|---|
| `decisions.yaml` | `decisions` | `title`, `status`, `context`, `decision` |
| `errors.yaml` | `errors` | `symptom` |
| `workflows.yaml` | `workflows` | `description`, and `command` or `steps` |
| `architecture.yaml` | `components` | `purpose` |

A decision's `status` is `proposed`, `accepted`, `rejected`, `deprecated` or `superseded`. Its id is in capitals, like `ADR-42` or `USE_REDIS`. `alternatives_considered` is optional, and it is often the most useful part.

```yaml
# .ai/decisions.yaml
version: '2.1'
decisions:
  ADR-42:
    title: Use Redis for sessions
    status: accepted
    context: Sessions have to survive a restart and be shared between servers.
    decision: Keep them in Redis with a one hour expiry.
    alternatives_considered:
      - name: Signed cookies
        rejected_because: We need to end a session from the server.
    affects_components: [api]
```

## One file per decision

A decision can also live in `.ai/decisions/<ID>.yaml`. The file has the same shape as `decisions.yaml`, with one entry, and the id is the file name. The example above would be `.ai/decisions/ADR-42.yaml` with nothing changed.

- Use either place or both. An id can only be in one of them.
- Two branches that each add a decision no longer edit the same file.
- `index.yaml` points at the folder and doesn't list its files, so a new decision never makes the index out of date.

## Links between entries

These fields hold ids. `aicac check` fails if the id doesn't exist.

| Field | In | Points to |
|---|---|---|
| `affects_components` | decisions | components |
| `superseded_by` | decisions | another decision |
| `touches_components` | workflows | components |
| `depends_on` | components | other components |

If `architecture.yaml` lists no components, `affects_components` and `touches_components` aren't checked.

## How a tool should read it

1. Find the id. Use `aicac list`, `index.yaml`, or a text search.
2. Read that entry and no more. `aicac show ADR-42` prints it.
3. Follow a link only if the question needs it.

## Levels

| Level | Needs |
|---|---|
| Minimal | A valid `context.yaml` |
| Standard | Two or three of the four optional files |
| Comprehensive | All four optional files |

The level counts files. It says nothing about how useful they are. An optional file doesn't count toward the level if more than half its lines say `TODO`. The check fails if every entrypoint and command in `context.yaml` is still `TODO`. `aicac badge` puts the level in your `README.md`.

## Versions

**2.1** adds one file per decision, and lets `rationale` be a paragraph as well as a list. To move from 2.0, set `version: '2.1'` in `context.yaml`. Until then, a badly shaped file in `.ai/decisions/` is only a warning, and links in it aren't checked. `aicac split` does the move for you: it gives every decision its own file and removes `decisions.yaml`. Some projects already have files in that folder that start with `id:` and lack the `decisions` key. `aicac split --records-only` adds it, and leaves `decisions.yaml` alone.

**2.0** keys every entry by id.

**1.x** used lists, like `decisions: [{id: ADR-1}]`, plus `common_commands` and `error_patterns`. The checker still accepts the lists and `common_commands`, which goes away in 3.0. It rejects `error_patterns`. `aicac migrate` rewrites all of them. It drops comments, so look at the diff before you commit.
