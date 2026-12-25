# Working on AICaC

AICaC is a spec for a `.ai/` folder, plus the tools that check it. This repository uses it too.

## Look things up

Past decisions and known errors are in `.ai/`. Run `uvx --from . aicac list` to see every entry on one line, and `uvx --from . aicac show ADR-008` to read one. Without the command, search `.ai/` for the id. Don't read whole files.

## Where things are

| Path | What it is |
|---|---|
| `spec/README.md`, `spec/v2/` | The spec and its schemas |
| `.github/actions/aicac-adoption/` | The GitHub Action, with its scripts and tests |
| `pyproject.toml` | Turns those same scripts and schemas into the `aicac` command |
| `skills/aicac/` | The skill. `.claude/skills/aicac/` and `.agents/skills/aicac/` link to it. |
| `validation/` | Token measurements and the sample project |

## Test

```bash
uv run --no-project --with-requirements .github/requirements-dev.txt pytest .github/actions/aicac-adoption/tests
uvx --from . aicac check
uvx --from . aicac check validation/examples/sample-project
```

`uvx` keeps the copy it built. Add `--no-cache` after you change a script.

## Rules

- A change to a schema also updates `spec/README.md` and one example, either this repository's `.ai/` or the sample project.
- The action runs in other people's repositories. It writes nothing unless `write` is `true` or `mode` is `setup`, every action is pinned to a full commit, and every Python package is locked by hash. `test_action_safety.py` checks this.
- Don't claim that AICaC makes answers better, or quote a saving, without a measurement in `validation/`. Say whether a token count is exact or estimated.
- Name only public projects in examples.
- Use [Conventional Commits](https://www.conventionalcommits.org/). Releases and the changelog are built from them.
- Commit messages can't have a Claude co-author line or a Claude session link. The hook in `.githooks/` and a CI check both block them. Turn the hook on with `git config core.hooksPath .githooks`.
