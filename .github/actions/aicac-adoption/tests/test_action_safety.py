"""The action runs in other people's repositories, so these are hard rules."""

import subprocess
from pathlib import Path

import yaml

ACTION_FILE = Path(__file__).parents[1] / "action.yml"
ACTION = yaml.safe_load(ACTION_FILE.read_text())
STEPS = {step["name"]: step for step in ACTION["runs"]["steps"]}


def run_step(name, cwd, **env):
    script = "pip() { :; }\n" + STEPS[name]["run"]
    return subprocess.run(
        ["bash", "-eo", "pipefail", "-c", script],
        cwd=cwd,
        env={"PATH": "/usr/bin:/bin", **env},
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_never_installs_code_from_a_git_url():
    assert "git+" not in ACTION_FILE.read_text()


def test_old_toon_inputs_are_accepted_but_off():
    for name in ("generate-toon", "suggest-toon"):
        assert ACTION["inputs"][name]["default"] == ""


def test_leftover_toon_files_get_a_warning(tmp_path):
    (tmp_path / ".ai").mkdir()
    step = "Install dependencies"
    off = {"PROJECT_PATH": ".", "GENERATE_TOON": "", "SUGGEST_TOON": ""}

    assert run_step(step, tmp_path, **off) == ""
    assert "::warning::" in run_step(step, tmp_path, **{**off, "SUGGEST_TOON": "true"})

    (tmp_path / ".ai" / "context.toon").touch()
    assert ".ai/*.toon" in run_step(step, tmp_path, **off)
