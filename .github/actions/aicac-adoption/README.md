# AICaC Adoption & Maintenance Action

A comprehensive GitHub Action to help projects adopt and maintain AICaC (AI Context as Code) compliance.

## When to use this action

AICaC has three adoption channels. This action is **one of them**:

| Channel | When | Audience |
|---|---|---|
| [Claude Code skill](../../../.claude/skills/aicac/SKILL.md) | Interactive session | Developer using Claude Code |
| MCP server *(planned — see [design doc](../../../validation/docs/mcp-server-design.md))* | Interactive session | Any MCP-capable tool (Cursor, Windsurf, Continue, Zed, …) |
| **This action** | **CI, on push/PR** | **Repo maintainer enforcing compliance; no AI tool in the loop** |

Use this action when you want CI-time bootstrap, validation, or migration — not when you're looking for an AI assistant to populate files interactively.

## Features

### 🚀 Setup Mode
Automatically bootstrap AICaC adoption in your project:
- Creates `.ai/` directory structure
- Generates initial `context.yaml` with TODO markers
- Opens a PR with adoption guide
- Future: AI-assisted content generation

### 🔄 Maintain Mode (Default)
Checks `.ai/` on every run and changes nothing:
- Fails if a file is invalid, or if a committed `.ai/index.yaml` is out of date
- Warns if the README badge is wrong, or if `.ai/` still uses the v1 shape. The index is checked once it is on v2
- Leaves an index alone if it was not made by our generator
- Set `write: 'true'` to get a pull request with the fixes instead

### ✅ Validate Mode
Runs the compliance check without badge, index, migration-PR, or TOON maintenance writes. Set
`strict: 'true'` to make warnings and errors fail the Action. Strict mode remains a hard gate when
a migration is staged; only non-strict migration runs may continue so the migration PR can open.

## Usage

### Option 1: Bootstrap AICaC (For New Adopters)

Add this workflow to a project that doesn't have `.ai/` yet:

```yaml
# .github/workflows/adopt-aicac.yml
name: Adopt AICaC

on:
  workflow_dispatch:  # Manual trigger

jobs:
  bootstrap:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Bootstrap AICaC
        uses: eFAILution/AICaC/.github/actions/aicac-adoption@main
        with:
          mode: setup
          github-token: ${{ secrets.GITHUB_TOKEN }}
```

Run manually to create a PR that adds `.ai/` directory.

### Option 2: Check every change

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
      - uses: eFAILution/AICaC/.github/actions/aicac-adoption@<full commit SHA> # pick a release
```

To get fixes as a pull request, add `write: 'true'` and give the job these permissions:

```yaml
    permissions:
      contents: write
      pull-requests: write
```

The pull request only opens from your default branch. GitHub signs its commit when you use the default token or a GitHub App token, so it works with rules that need signed commits. A personal access token gives an unsigned commit. Nothing is ever pushed straight to your branches.

### Option 3: Validation Only (No Auto-Updates)

```yaml
- name: Validate AICaC
  uses: eFAILution/AICaC/.github/actions/aicac-adoption@main
  with:
    mode: validate
```

## Inputs

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `mode` | Operation mode: `setup`, `maintain`, or read-only `validate` | `maintain` | No |
| `github-token` | GitHub token for creating PRs | `${{ github.token }}` | No |
| `project-path` | Path to project directory | `.` | No |
| `write` | Open a pull request with fixes. Without it, the badge, index and migration settings below only report. | `false` | No |
| `update-badge` | Auto-update badge in README | `true` | No |
| `strict` | Pass `--strict` so warnings and errors always fail (`maintain` or `validate`, including staged migration) | `false` | No |
| `auto-migrate` | In `maintain`, stage and open a PR for v1.x → v2.0 migration when needed | `true` | No |
| `regenerate-index` | Keep `.ai/index.yaml` in sync each maintain run | `true` | No |
| `install-shims` | Comma-separated platforms to scaffold in setup mode: `cursor`, `copilot`, `windsurf`, `aider`, or `all`. **Transitional** — see note below. | `""` | No |
| `generate-toon` | **Deprecated**, no-op. TOON support was removed. | `""` | No |
| `suggest-toon` | **Deprecated**, no-op. TOON support was removed. | `""` | No |
| `with-ai` | **Deprecated** — no-op. Use the skill or MCP server. | `false` | No |
| `ai-service` | **Deprecated** — no-op. | `github-copilot` | No |

## Outputs

| Output | Description |
|--------|-------------|
| `compliance-level` | Current level: `None`, `Minimal`, `Standard`, `Comprehensive` |
| `badge-url` | Recommended badge URL |
| `pr-number` | PR number if created (setup mode) |
| `setup-needed` | Whether `.ai/` needs to be created |
| `migration-needed` | `true` if v1.x `.ai/` shape was detected |
| `index-stale` | `true` if `.ai/index.yaml` is missing or out of date |
| `schema-violations` | Count of schema violations (0 if clean) |

### About `install-shims`

Platform shim files (`.cursor/rules/aicac.mdc`, `.github/copilot-instructions.md`, `.windsurfrules`, `CONVENTIONS.md`) each contain a 5–10 line pointer telling that platform's AI to read `AGENTS.md` first. They're useful today for tools that don't yet consume MCP.

The durable cross-platform story is different: once the AICaC MCP server ships (see [`validation/docs/mcp-server-design.md`](../../../validation/docs/mcp-server-design.md)), any MCP-capable tool will receive both the capabilities *and* the procedural knowledge from one source — and no per-tool shim will be needed. Treat `install-shims` as a bridge, not a permanent adoption path.

## Scripts

The action includes three Python scripts in the `scripts/` directory:

### scripts/bootstrap.py
Creates initial `.ai/` structure:
- Analyzes project (package.json, requirements.txt, etc.)
- Generates `context.yaml` with project-specific defaults
- Creates README.md with next steps
- Generates PR description

**Standalone usage:**
```bash
python scripts/bootstrap.py /path/to/project
python scripts/bootstrap.py . --pr-body  # Generate PR description
```

### scripts/validate.py
Validates AICaC compliance:
- Checks for `.ai/` directory
- Validates `context.yaml` structure
- Counts optional files
- Determines compliance level

**Standalone usage:**
```bash
python scripts/validate.py /path/to/project
python scripts/validate.py . --json-output validation.json
```

### scripts/update_badge.py
Updates badge in README.md:
- Finds existing AICaC badge or adds new one
- Updates badge to match compliance level
- Preserves other badges and formatting

**Standalone usage:**
```bash
python scripts/update_badge.py Comprehensive --project-path=.
python scripts/update_badge.py Standard --check-only  # Just check, don't update
```

## Testing

Comprehensive pytest test suite in `tests/` directory:

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=scripts --cov-report=html

# Run specific test file
pytest tests/test_bootstrap.py -v

# Run specific test
pytest tests/test_validate.py::TestAICaCValidator::test_validate_comprehensive_compliance -v
```

**Test Coverage:**
- `test_bootstrap.py` - Bootstrap functionality tests
- `test_validate.py` - Validation logic tests
- `test_update_badge.py` - Badge updating tests
- `conftest.py` - Shared fixtures and test utilities

Target coverage: 80%+

## Examples

### Full Setup to Maintenance Workflow

**Step 1:** Bootstrap (one-time)
```yaml
# Triggered manually or via workflow_dispatch
- uses: eFAILution/AICaC/.github/actions/aicac-adoption@main
  with:
    mode: setup
```

**Step 2:** Human reviews and merges PR, completes TODOs

**Step 3:** Enable continuous maintenance
```yaml
# Runs on every .ai/ change
- uses: eFAILution/AICaC/.github/actions/aicac-adoption@main
  with:
    mode: maintain
```

### Conditional Setup

Only run setup if `.ai/` doesn't exist:

```yaml
- uses: eFAILution/AICaC/.github/actions/aicac-adoption@main
  id: aicac
  with:
    mode: setup

- name: Notify if PR created
  if: steps.aicac.outputs.setup-needed == 'true'
  run: |
    echo "Created PR #${{ steps.aicac.outputs.pr-number }}"
```

## AI-Assisted Setup (Future)

Future versions will support AI-assisted population of `.ai/` files:

```yaml
- uses: eFAILution/AICaC/.github/actions/aicac-adoption@main
  with:
    mode: setup
    with-ai: 'true'
    ai-service: 'openai'
  env:
    OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
```

For now, use your AI coding assistant interactively:
1. Action creates `.ai/` with TODO markers
2. Open files in editor with Copilot/Cursor/Claude Code
3. Ask AI to complete based on project analysis
4. Review and refine

## Compliance Levels

| Level | Requirements | Badge |
|-------|-------------|-------|
| **Comprehensive** | All 5 core files | ![Comprehensive](https://img.shields.io/badge/AICaC-Comprehensive-success.svg) |
| **Standard** | `context.yaml` + 2+ optional | ![Standard](https://img.shields.io/badge/AICaC-Standard-brightgreen.svg) |
| **Minimal** | Valid `context.yaml` only | ![Minimal](https://img.shields.io/badge/AICaC-Minimal-green.svg) |
| **None** | No `.ai/` or invalid | ![Not Adopted](https://img.shields.io/badge/AICaC-Not%20Adopted-red.svg) |

## Contributing

Improvements welcome:
- Better AI integration
- Support for more project types
- Additional validation rules
- IDE integrations

Open issues at [AICaC repository](https://github.com/eFAILution/AICaC).

## License

MIT (same as AICaC code)
