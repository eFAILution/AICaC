# Add `.ai/` to a project

1. Run `aicac init`. It creates `.ai/context.yaml` and never replaces one that exists.
2. Replace every `TODO` with something you looked up. Read the project's manifest (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`), its `Makefile`, and the first part of its README. If you can't tell what the project is for, ask the user.
3. Correct `project.name` and `project.type`. The starter guesses them, and often gets them wrong. The allowed values are in `schemas/context.schema.json`.
4. Ask the user what a new person on the project gets wrong or keeps asking about. Search closed issues, long commit messages and code comments for decisions and fixes that aren't obvious.
5. Write those as entries in `decisions.yaml` and `errors.yaml`. If there are none yet, don't create the files.
6. Add `workflows.yaml` or `architecture.yaml` only for something the code and scripts don't show.
7. Tell assistants the folder is there. Add this to `AGENTS.md`, with the commit you used:

   ```markdown
   Past decisions and known errors are in `.ai/`. This lists every entry on one line:
   `uvx --from git+https://github.com/eFAILution/AICaC@<full commit SHA> aicac list`
   To read one, use `aicac show <id>` in place of `aicac list`. If you can't run it,
   search `.ai/` for a word from the question. Don't read whole files.
   ```

8. Run `aicac check`.

Don't make up a reason for a decision. If you can't find why, ask, or leave it out.

Don't add files to reach a higher level. The level counts files, not how useful they are.
