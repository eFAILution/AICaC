# Answer a question from `.ai/`

| The question | Where to look |
|---|---|
| Why is it like this? What else was considered? | `aicac list decisions` |
| What does this error mean? | `aicac list errors` |
| How do I do X here? | `aicac list workflows` |
| What depends on this? | `aicac list components` |
| How do I run or test it? | `.ai/context.yaml`, which is short |

1. Pick the entry by its title and run `aicac show <id>`. It takes several ids at once.
2. If the entry names a component or another decision, and the question needs it, show that one too.
3. Check that the code still matches. An entry records what was true when someone wrote it.
4. Name the id in your answer, like `ADR-42`, so the user can find it.

Without the command, search `.ai/` for a word from the question, then read from the matching id to the next id at the same indent. A file in `.ai/decisions/` is named by its id.

Don't read a whole `decisions.yaml` or `errors.yaml`. In one public project that costs 44,691 tokens, and a typical entry is 942.

If nothing fits, say so and use the code.
