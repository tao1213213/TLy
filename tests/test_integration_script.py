import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "test.sh"


def test_integration_script_has_valid_shell_syntax(bash_executable):
    subprocess.run([bash_executable, "-n", SCRIPT.name], check=True, cwd=ROOT)


def test_integration_script_exercises_the_current_cli_contract():
    text = SCRIPT.read_text(encoding="utf-8")

    assert 'pip install --quiet -c "$REPO_ROOT/constraints.txt"' in text
    assert 'TEST_DIR=$(cd "$TEST_DIR" && pwd -P)' in text
    assert 'export HOME="$TEST_DIR/home"' in text
    assert "sys.version_info >= (3, 10)" in text
    assert 'PYTHON_CMD=("$REPO_ROOT/.venv/bin/python")' in text
    assert 'venv/Scripts/activate' in text
    assert "tly-reach install --env=auto --safe" in text
    assert "tly-reach install --env=auto --system --dry-run" in text
    assert "tly-reach doctor --json" in text
    assert 'pytest "$REPO_ROOT/tests" -q' in text

    nonexistent_commands = (
        "tly-reach read ",
        "tly-reach search ",
        "tly-reach search-github ",
        "tly-reach search-twitter ",
        "tly-reach search-reddit ",
        "tly-reach search-youtube ",
        "tly-reach search-bilibili ",
        "tly-reach search-xhs ",
    )
    assert not any(command in text for command in nonexistent_commands)
