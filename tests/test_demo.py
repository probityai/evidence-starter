import shutil
import subprocess
import sysconfig
from pathlib import Path

import pytest

from evidence_starter.demo import main, retain, verify, write_claim


def test_true_report_is_supported(tmp_path: Path) -> None:
    assert main([str(tmp_path / "run")]) == 0


def test_false_report_is_contradicted(tmp_path: Path) -> None:
    run = tmp_path / "run"
    decision = verify(*write_claim(run, retain(run), completion_recorded=False))
    assert decision["decision"] == "contradicted"


def test_tampered_history_is_refused(tmp_path: Path) -> None:
    run = tmp_path / "run"
    case, policy = write_claim(run, retain(run), completion_recorded=True)
    history = run / "history.jsonl"
    history.write_bytes(history.read_bytes().replace(b"write-1", b"write-2"))
    with pytest.raises(subprocess.CalledProcessError) as refused:
        verify(case, policy)
    assert refused.value.returncode == 2  # invalid evidence: no verdict at all


@pytest.mark.parametrize(
    ("claim", "exit_code", "verdict"),
    [
        ("true", 0, "supported (assertion_matches_authenticated_history)"),
        ("false", 1, "contradicted (assertion_differs_from_authenticated_history)"),
    ],
)
def test_installed_command(tmp_path: Path, claim: str, exit_code: int, verdict: str) -> None:
    """Check the installed executable, including the negative example's exit status."""
    command = shutil.which("evidence-starter", path=sysconfig.get_path("scripts"))
    assert command is not None, "the installed evidence-starter executable is missing"
    run = tmp_path / "fresh run"
    result = subprocess.run(
        [command, str(run), "--claim", claim], capture_output=True, text=True, check=False
    )
    assert result.returncode == exit_code, result.stderr
    assert f"decision: {verdict}" in result.stdout.splitlines()
