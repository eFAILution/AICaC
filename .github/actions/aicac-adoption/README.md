# AICaC GitHub Action

Checks a project's `.ai/` folder on every change. It only reads, unless you ask it to write.

```yaml
# .github/workflows/aicac.yml
name: AICaC

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  aicac:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: eFAILution/AICaC/.github/actions/aicac-adoption@<full commit SHA>
```

Change `main` if your default branch has another name. Take the full commit from the [releases page](https://github.com/eFAILution/AICaC/releases). This page describes releases after 0.6.0.

## What it reports

| Problem | Result |
|---|---|
| A file is invalid, or links to an id that doesn't exist | Fails |
| `.ai/index.yaml` is committed and out of date | Fails, and prints a patch that fixes it. With `write` on, it doesn't fail. |
| The README badge is missing or wrong | Warns |
| `.ai/` still has the v1 shape | Warns. The index and badge are checked once it is on v2. If the move to v2 leaves errors, it only warns about those too, unless `strict` is on. |

If you write `index.yaml` by hand or with your own tool, the action doesn't check or change it.

## Get fixes as a pull request

Set `write: 'true'` and give the job two permissions. The rest of the file stays the same.

```yaml
jobs:
  aicac:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: eFAILution/AICaC/.github/actions/aicac-adoption@<full commit SHA>
        with:
          write: 'true'
```

On your default branch, the action then opens one pull request from `aicac/update` with the index, the badge and any move to v2. On other branches it only reports. It never pushes to your own branches.

GitHub signs the commit if you use the default token or a GitHub App token. A personal access token gives an unsigned commit. Your repository also has to allow Actions to create pull requests, under Settings, Actions, General. GitHub doesn't start your other checks on a pull request made with the default token. Close and reopen it to start them.

## Set up a new project

`mode: setup` opens a pull request that adds a starter `.ai/` to a project that has none. It needs the same two permissions, but not `write`. The check fails while the file is still the empty starter, so replace the `TODO` lines. Running `aicac init` on your computer does the same thing.

## Inputs

| Input | Default | What it does |
|---|---|---|
| `mode` | `maintain` | `maintain` runs every check above. `validate` only checks that the files are valid. `setup` adds a starter. |
| `write` | `false` | Opens a pull request with fixes |
| `strict` | `false` | Turns the checker's warnings into failures |
| `project-path` | `.` | The folder that holds `.ai/` |
| `update-badge` | `true` | Checks the badge |
| `regenerate-index` | `true` | Checks the index |
| `auto-migrate` | `true` | Moves v1 files to v2 before checking them. Nothing is committed unless `write` is on. |
| `install-shims` | none | In setup mode, also writes files that point other tools at `AGENTS.md`. Takes `cursor`, `copilot`, `windsurf`, `aider` or `all`. |
| `github-token` | the job's token | Used to open pull requests |

`generate-toon`, `suggest-toon`, `with-ai` and `ai-service` are still accepted and do nothing.

## Outputs

| Output | Value |
|---|---|
| `compliance-level` | `None`, `Minimal`, `Standard` or `Comprehensive` |
| `badge-url` | The badge for that level, or a "Migrating" badge while a move to v2 still has errors |
| `schema-violations` | How many errors were found |
| `index-stale` | `true` if the index is missing or out of date |
| `migration-needed` | `true` if `.ai/` has the v1 shape |
| `setup-needed` | `true` if there is no `.ai/` |
| `pr-number` | The pull request opened in setup mode |

## Work on the action

Run the tests from the top of the repository:

```bash
uv run --no-project --with-requirements .github/requirements-dev.txt pytest .github/actions/aicac-adoption/tests
```

The Python packages are locked by hash. After you edit a `requirements.in`, rebuild the lock with the command at the top of the matching `requirements.txt`, and copy the versions into `pyproject.toml`.
