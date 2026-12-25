# What we measured

## Tokens

Reading one entry is far cheaper than reading a whole file. The [main README](../README.md#does-it-save-tokens) has exact counts for two public projects. To count your own:

```bash
make setup
python validation/scripts/entry_size.py path/to/your/project
```

The counts are from 24 December 2026, at Argus commit `a425c4a` and gitlab-component-helper commit `23745c2`.

Reading everything costs more than having no `.ai/` at all. In April 2026 we counted the sample project, with an estimate of one token per four bytes:

| What the assistant loads | Tokens per question |
|---|---:|
| `README.md` | 859 |
| `README.md` and `AGENTS.md` | 1,299 |
| `AGENTS.md` and the one `.ai/` file it points to | 1,059 |
| All of it | 3,569 |

The raw data is in [`examples/results/`](examples/results/). Early versions of this project claimed a 40 to 60% saving. No data supported that, and we took it back.

## Answers

We don't know if AICaC makes answers better. We ran [one pilot](examples/results/2026-04-live-claude-pilot.md) with four questions, one try each. It gave each assistant fixed files and blocked it from looking anything up. That is too small and too artificial to prove anything.

A real test needs many tries per question, on several projects, with an assistant that can read files by itself.

## Measure it yourself

```bash
make setup
make measure-all      # counts tokens on the sample project, no API needed
make perf-estimate    # shows what a live test would cost
```

`make help` lists the live tests. Some use paid APIs. [`examples/sample-project/`](examples/sample-project/) is the project they run on.
