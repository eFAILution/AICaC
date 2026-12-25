---
name: aicac
description: Use when the working directory contains a `.ai/` directory, or when the user asks to adopt AICaC (AI Context as Code), validate `.ai/` compliance, populate `.ai/` files, answer questions using AICaC structured context, or keep `.ai/` in sync after code changes. Finds the one entry that answers a question (a decision, known error, workflow or component) and reads only that, not whole files.
---

# AICaC

`.ai/` holds decisions, known errors and commands that the code doesn't show. Every entry has an id. Read one entry at a time.

## The command

Every recipe uses `aicac`. Find a way to run it, in this order:

1. The `aicac` command, if it is installed.
2. `uvx --from git+https://github.com/eFAILution/AICaC@<full commit SHA> aicac`. Reuse the commit from the project's own workflow if it has one. If not, take the newest release after 0.6.0 and tell the user which commit you picked.
3. In the AICaC repository itself, `uvx --from . aicac`.

If none of these work, you can still read and write the files. Tell the user they were not checked.

## Answer a question

1. Run `aicac list`, or `aicac list decisions`, `errors`, `workflows` or `components`.
2. Run `aicac show <id>` for the one that fits.

More in [`router.md`](router.md).

## Other jobs

Open only the recipe you need.

- Add `.ai/` to a project: [`bootstrap.md`](bootstrap.md)
- Check it: [`validate.md`](validate.md)
- Update it after a code change: [`sync.md`](sync.md)
- Move it to a newer spec: [`migrate.md`](migrate.md)

## Rules

- Never put secrets, internal addresses or private names in `.ai/`.
- Write down what the code can't show. Don't describe what it does show.
- Ids in `affects_components`, `touches_components`, `depends_on` and `superseded_by` have to exist.
- Run `aicac check` before you say you are done.

The exact rules are the JSON Schemas in [`schemas/`](schemas/).
