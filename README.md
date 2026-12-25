# AI Context as Code (AICaC)

[![AICaC](https://img.shields.io/badge/AICaC-Comprehensive-success.svg)](https://github.com/eFAILution/AICaC)

AICaC is a folder called `.ai/` that holds what an AI coding assistant can't work out from your code: why you made a decision, what fixes a known error, which odd command runs the tests. The files are YAML. Every entry has an id, so a tool can look up one entry, and a checker catches mistakes.

```yaml
# .ai/errors.yaml
version: '2.1'
errors:
  PORT_IN_USE:
    symptom: "Address already in use: port 8000"
    common_causes: [An old dev server is still running]
    solutions: ["Run: make stop"]
```

## What belongs in it

| Worth writing down | Leave out |
|---|---|
| Decisions, and the options you turned down | A tour of the folders |
| Errors with a fix that isn't obvious | What a function does |
| Commands that surprise people | Commands already in `package.json` or the `Makefile` |

Assistants read code well. [One 2026 study](https://arxiv.org/abs/2602.11988) found that context files did not generally help agents finish tasks, raised cost by about 20%, and that overviews of the code did not help. Keep `context.yaml` and `architecture.yaml` short.

## Start

You need [uv](https://docs.astral.sh/uv/). Take the full commit from the newest entry on the [releases page](https://github.com/eFAILution/AICaC/releases). The `aicac` command is in every release after 0.6.0. A tag can be moved to different code later, and a full commit can't.

```bash
alias aicac='uvx --from git+https://github.com/eFAILution/AICaC@<full commit SHA> aicac'

aicac init     # create .ai/context.yaml and a short .ai/README.md
aicac check    # fails while the file is still the empty starter
```

Replace every `TODO` line. Then add this to your `AGENTS.md`, with the same commit, so assistants know the folder is there:

```markdown
Past decisions and known errors are in `.ai/`. This lists every entry on one line:
`uvx --from git+https://github.com/eFAILution/AICaC@<full commit SHA> aicac list`
To read one, use `aicac show <id>` in place of `aicac list`. If you can't run it,
search `.ai/` for a word from the question. Don't read whole files.
```

Claude Code reads `AGENTS.md` only when there is no `CLAUDE.md`. If you have both, put `@AGENTS.md` in your `CLAUDE.md`.

To check every pull request, use the [GitHub Action](.github/actions/aicac-adoption/README.md). To let an assistant write the files with you, install the [skill](skills/aicac/SKILL.md):

```bash
git clone https://github.com/eFAILution/AICaC
mkdir -p ~/.claude/skills && cp -RL AICaC/skills/aicac ~/.claude/skills/    # Claude Code
mkdir -p ~/.agents/skills && cp -RL AICaC/skills/aicac ~/.agents/skills/    # tools that read .agents/skills/
```

Restart the tool afterwards.

## Commands

| Command | What it does |
|---|---|
| `aicac check` | Checks every file, the links between them, and the index |
| `aicac list [kind]` | Prints each entry's id, status and title on one line |
| `aicac show <id>` | Prints one entry |
| `aicac init` | Creates a starter `context.yaml` and a short README |
| `aicac index` | Rebuilds `.ai/index.yaml`, replacing what is there |
| `aicac split` | Gives every decision its own file |
| `aicac badge` | Sets the badge in your `README.md` |
| `aicac migrate` | Moves a v1 `.ai/` to v2 |
| `aicac shims --platforms=cursor` | Writes files that point other tools at `AGENTS.md` |

## Does it save tokens?

It does if the assistant reads one entry. It costs more if the assistant reads the whole folder.

These are exact counts (o200k tokenizer, December 2026) for answering one question about a past decision. The typical entry is the median.

| Project | Decisions | All of `decisions.yaml` | Typical entry |
|---|---:|---:|---:|
| [Argus](https://github.com/huntridge-labs/argus) | 44 | 44,691 | 942 |
| [gitlab-component-helper](https://github.com/eFAILution/gitlab-component-helper) | 20 | 5,287 | 202 |

We have not shown that assistants give better answers with AICaC. [What we measured, and what we haven't](validation/README.md).

## More

- [The spec](spec/README.md) has every file, rule and version.
- [The GitHub Action](.github/actions/aicac-adoption/README.md) has its settings and permissions.
- [Contributing](AGENTS.md) covers tests and conventions.

The code and the skill are under [MIT](LICENSE-CODE). The spec and docs are under [CC BY-SA 4.0](LICENSE-DOCS).
