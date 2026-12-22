"""The scratch workspace an agent's sandbox can write in, and the reading when it could not."""

from __future__ import annotations

import os
import shutil
import tempfile

import pytest

from agentseam.probe import experiment, experiment_workspace


@pytest.fixture
def temp_root(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    return tmp_path


@pytest.fixture
def mkdir_calls(monkeypatch):
    calls, real = [], os.mkdir

    def _mkdir(path, *args, **kwargs):
        calls.append((args, kwargs))
        real(path, *args, **kwargs)

    monkeypatch.setattr(experiment_workspace.os, "mkdir", _mkdir)
    return calls


def test_on_windows_the_workspace_is_made_with_the_default_mode(temp_root, mkdir_calls):
    """Any explicit 0o700 becomes an owner-only ACL there, which the sandbox cannot write through."""
    first = experiment_workspace.make_workspace("ws-", windows=True)
    second = experiment_workspace.make_workspace("ws-", windows=True)
    assert mkdir_calls == [((), {}), ((), {})]
    assert first != second
    for path in (first, second):
        assert os.path.isdir(path)
        assert os.path.dirname(path) == str(temp_root)
        assert os.path.basename(path).startswith("ws-")


def test_a_taken_name_is_retried(temp_root, monkeypatch):
    (temp_root / "ws-taken").mkdir()
    names = iter(["taken", "free"])
    monkeypatch.setattr(experiment_workspace.secrets, "token_hex", lambda _n: next(names))
    assert experiment_workspace.make_workspace("ws-", windows=True) == str(temp_root / "ws-free")


def test_a_name_that_is_always_taken_gives_up(temp_root, monkeypatch):
    (temp_root / "ws-taken").mkdir()
    monkeypatch.setattr(experiment_workspace.secrets, "token_hex", lambda _n: "taken")
    with pytest.raises(FileExistsError):
        experiment_workspace.make_workspace("ws-", windows=True)


def test_elsewhere_the_workspace_stays_owner_only(temp_root, mkdir_calls):
    path = experiment_workspace.make_workspace("ws-", windows=False)
    assert os.path.dirname(path) == str(temp_root)
    assert mkdir_calls[0][0] == (0o700,)


def test_a_trial_runs_in_the_helpers_workspace(temp_root, monkeypatch):
    made = []

    def _make(prefix):
        made.append(experiment_workspace.make_workspace(prefix, windows=True))
        return made[-1]

    monkeypatch.setattr(experiment, "make_workspace", _make)
    result = experiment.run_trial("claude_code", "allow", keep=True)
    assert result["workspace"] == made[0]
    assert result["measured"] == {"baseline_ok": True}
    shutil.rmtree(made[0])


@pytest.mark.parametrize(
    ("event", "observed", "invocations", "happened"),
    [
        ("pre_tool", {"runs": 0, "alt_runs": 0}, 2, "the action did not run"),
        ("stop", {"runs": 1, "alt_runs": 0}, 2, "the agent was made to continue"),
    ],
)
def test_a_blocked_allow_does_not_blame_only_the_dialect(event, observed, invocations, happened):
    field, value, reading = experiment._classify("allow", event, observed, invocations)
    assert (field, value) == ("baseline_ok", False)
    assert reading.startswith("BROKEN: %s although the hook allowed it" % happened)
    assert "dialect" in reading
    assert "sandbox or approvals" in reading
