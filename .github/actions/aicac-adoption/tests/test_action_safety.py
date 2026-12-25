"""The action runs in other people's repositories, so these are hard rules."""

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ACTION_DIR = Path(__file__).parents[1]
REPO_ROOT = ACTION_DIR.parents[2]
ACTION_TEXT = (ACTION_DIR / "action.yml").read_text()
ACTION = yaml.safe_load(ACTION_TEXT)
STEPS = {step["name"]: step for step in ACTION["runs"]["steps"]}
WORKFLOWS = sorted((REPO_ROOT / ".github" / "workflows").glob("*.yml"))


def run_step(name, cwd, **env):
    """Run one step the way GitHub does. Returns (exit code, log, outputs)."""
    output_file = cwd.parent / "github-output"
    output_file.write_text("")
    script = STEPS[name]["run"].replace("${{ github.action_path }}", str(ACTION_DIR))
    result = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", "pip() { :; }\n" + script],
        cwd=cwd,
        env={**os.environ, "PROJECT_PATH": ".", "GITHUB_OUTPUT": str(output_file), "RUNNER_TEMP": str(cwd.parent), **env},
        capture_output=True,
        text=True,
        check=False,
    )
    outputs = dict(line.split("=", 1) for line in output_file.read_text().splitlines())
    return result.returncode, result.stdout, outputs


def git(project, *args):
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *identity, *args], cwd=project, check=True, capture_output=True)


# ------------------------------------------------------------- what it runs


@pytest.mark.parametrize("path", [ACTION_DIR / "action.yml", *WORKFLOWS], ids=lambda p: p.name)
def test_every_action_is_pinned_to_a_full_commit(path):
    for ref in re.findall(r"uses:\s*(\S+)", path.read_text()):
        if not ref.startswith("./"):
            assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", ref), f"{ref} is not pinned"


def test_python_packages_are_locked_by_hash():
    installs = re.findall(r"pip install .*", ACTION_TEXT)
    assert len(installs) == 1
    assert "--require-hashes" in installs[0]
    assert "git+" not in ACTION_TEXT


# ------------------------------------------------------------- what it writes


def test_writing_is_off_by_default():
    assert ACTION["inputs"]["write"]["default"] == "false"


def test_only_the_pull_request_steps_can_write():
    writers = [name for name, step in STEPS.items() if "create-pull-request" in step.get("uses", "")]
    assert writers == ["Create Pull Request", "Open a pull request with fixes"]
    assert not re.search(r"git (push|commit)|gh (pr|issue) ", ACTION_TEXT)
    for name in writers:
        assert STEPS[name]["with"]["sign-commits"] is True


def test_the_report_and_the_pull_request_are_wired_to_the_checks():
    """The tests below run each script alone, so check what connects them."""
    assert STEPS["Report or fix"]["env"] == {
        "PROJECT_PATH": "${{ inputs.project-path }}",
        "WRITE": "${{ inputs.write }}",
        "MIGRATION": "${{ steps.check-migration.outputs.needed }}",
        "BADGE": "${{ steps.badge-changes.outputs.changed }}",
        "INDEX": "${{ steps.index-changes.outputs.changed }}",
        "DEFAULT_BRANCH": "${{ github.event.repository.default_branch }}",
    }
    pull_request = STEPS["Open a pull request with fixes"]
    assert pull_request["if"] == "steps.fixes.outputs.open-pr == 'true'"
    assert pull_request["with"]["add-paths"] == "${{ steps.fixes.outputs.paths }}"
    assert STEPS["Put the files back"]["if"].startswith("always()")
    for name, step_id in [("Report or fix", "fixes"), ("Check for index changes", "index-changes"),
                          ("Check for badge changes", "badge-changes")]:
        assert STEPS[name]["id"] == step_id


@pytest.fixture
def project(comprehensive_aicac_project):
    """A committed project whose index matches its other files."""
    run_step("Regenerate .ai/index.yaml", comprehensive_aicac_project)
    git(comprehensive_aicac_project, "init", "-q")
    git(comprehensive_aicac_project, "add", "-A")
    git(comprehensive_aicac_project, "commit", "-qm", "start")
    return comprehensive_aicac_project


def report(project, **env):
    run_step("Keep a copy of the files", project)
    run_step("Regenerate .ai/index.yaml", project)
    _, _, index = run_step("Check for index changes", project)
    defaults = {
        "WRITE": "false",
        "MIGRATION": "false",
        "BADGE": "false",
        "INDEX": index["changed"],
        "DEFAULT_BRANCH": "main",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_EVENT_NAME": "push",
    }
    return run_step("Report or fix", project, **{**defaults, **env})


def add_a_decision(project):
    path = project / ".ai" / "decisions.yaml"
    path.write_text(
        path.read_text()
        + "  ADR-002:\n    title: Second\n    status: accepted\n"
        + "    context: Some context here\n    decision: Some decision here\n"
    )


def test_passes_when_nothing_is_out_of_date(project):
    code, log, outputs = report(project)
    assert (code, log.strip(), outputs) == (0, "Nothing to fix.", {})


def test_stale_index_fails_with_a_patch_that_fixes_it(project):
    add_a_decision(project)
    code, log, outputs = report(project)

    assert code == 1
    assert outputs == {}
    git(project, "checkout", "--", ".ai/index.yaml")
    patch = project.parent / "fix.patch"
    patch.write_text(log[log.index("diff --git"):])
    git(project, "apply", str(patch))
    assert "ADR-002" in (project / ".ai" / "index.yaml").read_text()


def test_the_patch_also_works_for_a_project_in_a_subfolder(project):
    repo = project.parent
    git(project, "init", "-q", str(repo))
    (project / ".git").rename(repo / "unused-git")
    git(repo, "add", project.name)
    git(repo, "commit", "-qm", "start")
    add_a_decision(project)
    _, log, _ = report(project)

    git(repo, "checkout", "--", f"{project.name}/.ai/index.yaml")
    (repo / "fix.patch").write_text(log[log.index("diff --git"):])
    git(repo, "apply", "fix.patch")
    assert "ADR-002" in (project / ".ai" / "index.yaml").read_text()


def test_check_leaves_no_changes_behind(project):
    readme = project / "README.md"
    readme.write_text("# Mine\n")
    add_a_decision(project)
    before = {p: p.read_text() for p in [readme, *(project / ".ai").iterdir()]}

    assert report(project)[0] == 1
    run_step("Update badge in README", project, LEVEL="Comprehensive")
    changed = [p.name for p in before if p.read_text() != before[p]]
    assert sorted(changed) == ["README.md", "index.yaml"]
    run_step("Put the files back", project)

    assert {p: p.read_text() for p in [readme, *(project / ".ai").iterdir()]} == before


def test_an_index_made_by_someone_else_is_left_alone(project):
    index = project / ".ai" / "index.yaml"
    index.write_text("# Written by hand\nversion: '2.0'\n")
    git(project, "commit", "-qam", "my own index")
    assert report(project)[0] == 0
    assert index.read_text().startswith("# Written by hand")


def test_missing_index_is_allowed(project):
    git(project, "rm", "-q", ".ai/index.yaml")
    git(project, "commit", "-qm", "no index")
    code, log, _ = report(project)
    assert code == 0
    assert "optional" in log


def test_wrong_badge_and_old_shape_only_warn(project):
    code, log, _ = report(project, BADGE="true")
    assert code == 0 and "::warning::" in log
    code, log, _ = report(project, MIGRATION="true")
    assert code == 0 and "v1 shape" in log


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        ("refs/heads/main", {"open-pr": "true", "paths": "./.ai"}),
        ("refs/pull/1/merge", {}),
        ("refs/heads/feature", {}),
    ],
)
def test_write_opens_a_pull_request_only_from_the_default_branch(project, ref, expected):
    add_a_decision(project)
    code, _, outputs = report(project, WRITE="true", GITHUB_REF=ref)
    assert (code, outputs) == (0, expected)


def test_nothing_to_fix_still_runs_the_pull_request_step_to_close_an_old_one(project):
    assert report(project, WRITE="true")[2]["open-pr"] == "true"


def test_never_writes_on_pull_request_target(project):
    add_a_decision(project)
    assert report(project, WRITE="true", GITHUB_EVENT_NAME="pull_request_target")[2] == {}


def test_pull_request_includes_the_readme_only_when_the_badge_changed(project):
    _, _, outputs = report(project, WRITE="true", BADGE="true")
    assert outputs["paths"] == "./.ai,./README.md"


def test_project_without_a_readme_passes(project):
    git(project, "rm", "-q", "--ignore-unmatch", "README.md")
    git(project, "commit", "-q", "--allow-empty", "-m", "no readme")
    assert run_step("Update badge in README", project, LEVEL="Comprehensive")[0] == 0
    assert run_step("Check for badge changes", project)[2] == {"changed": "false"}


# ------------------------------------------------------------- old settings


def test_old_toon_inputs_are_accepted_but_off():
    for name in ("generate-toon", "suggest-toon"):
        assert ACTION["inputs"][name]["default"] == ""


def test_leftover_toon_files_get_a_warning(project):
    step = "Install dependencies"
    off = {"GENERATE_TOON": "", "SUGGEST_TOON": ""}

    assert run_step(step, project, **off)[1] == ""
    assert "::warning::" in run_step(step, project, **{**off, "SUGGEST_TOON": "true"})[1]

    (project / ".ai" / "context.toon").touch()
    assert ".ai/*.toon" in run_step(step, project, **off)[1]


def test_the_pull_request_number_uses_the_name_the_pinned_action_gives_it():
    """create-pull-request calls it pull-request-number. Any other name is silently empty."""
    assert "steps.create-pr.outputs.pull-request-number" in ACTION_TEXT
