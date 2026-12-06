"""White-box tests for cloner.py (Phase 4).

Before Phase 4 this module had 63% coverage: the code that talks to the GitHub
API and runs git was never executed in tests. These tests replace the network
and git with fakes, so every branch can be driven on purpose.
"""

import io
import json
import subprocess
import urllib.error
from pathlib import Path

import pytest

from app import cloner, config
from app.cloner import FetchError, _is_test_file, build_snapshot, check_repository_metadata, clone_repository
from app.repo_url import parse_repo_url

REF = parse_repo_url("https://github.com/example/sample")


# --- check_repository_metadata: one test per path (McCabe 6) ----------------------

class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_urlopen(payload=None, error=None):
    def urlopen(request, timeout):
        assert request.full_url == "https://api.github.com/repos/example/sample"  # host is fixed (R4)
        if error:
            raise error
        return FakeResponse(payload if isinstance(payload, bytes) else json.dumps(payload).encode())

    return urlopen


def http_error(code):
    return urllib.error.HTTPError("https://api.github.com", code, "error", {}, None)


def test_metadata_404_means_not_found_or_private(monkeypatch):
    monkeypatch.setattr(cloner.urllib.request, "urlopen", fake_urlopen(error=http_error(404)))
    with pytest.raises(FetchError, match="not found or not public"):
        check_repository_metadata(REF)


def test_metadata_rate_limit_skips_the_check(monkeypatch):
    """403 (rate limit) must not block the analysis; size is enforced again after cloning."""
    monkeypatch.setattr(cloner.urllib.request, "urlopen", fake_urlopen(error=http_error(403)))
    assert check_repository_metadata(REF) == {}


def test_metadata_network_error_skips_the_check(monkeypatch):
    monkeypatch.setattr(cloner.urllib.request, "urlopen", fake_urlopen(error=urllib.error.URLError("offline")))
    assert check_repository_metadata(REF) == {}


def test_metadata_invalid_json_skips_the_check(monkeypatch):
    monkeypatch.setattr(cloner.urllib.request, "urlopen", fake_urlopen(payload=b"<html>not json</html>"))
    assert check_repository_metadata(REF) == {}


def test_metadata_private_repository_rejected(monkeypatch):
    monkeypatch.setattr(cloner.urllib.request, "urlopen", fake_urlopen({"private": True, "size": 10}))
    with pytest.raises(FetchError, match="Private"):
        check_repository_metadata(REF)


@pytest.mark.parametrize("size_mb, accepted", [(199, True), (200, True), (201, False)])
def test_metadata_size_boundary(monkeypatch, size_mb, accepted):
    """TC-05 (boundary value analysis): 200 MB is the last accepted size."""
    monkeypatch.setattr(cloner.urllib.request, "urlopen",
                        fake_urlopen({"private": False, "size": size_mb * 1024}))
    if accepted:
        assert check_repository_metadata(REF)["size"] == size_mb * 1024
    else:
        with pytest.raises(FetchError, match="larger than 200 MB"):
            check_repository_metadata(REF)


# --- clone_repository -------------------------------------------------------------

class FakeGit:
    """Records git calls and answers like git would."""

    def __init__(self, clone_rc=0, timeout=False):
        self.calls = []
        self.clone_rc = clone_rc
        self.timeout = timeout

    def __call__(self, command, *, timeout, env=None, checkpoint=None):
        self.calls.append((command, env))
        if "clone" in command:
            if self.timeout:
                raise subprocess.TimeoutExpired(command, timeout)
            destination = Path(command[-1])
            (destination / ".git").mkdir(parents=True)
            return subprocess.CompletedProcess(command, self.clone_rc, "", "")
        return subprocess.CompletedProcess(command, 0, "0123abcd\n", "")


def test_clone_success_returns_sha_and_removes_git_folder(monkeypatch, tmp_path):
    git = FakeGit()
    monkeypatch.setattr(cloner, "run_process", git)
    destination = tmp_path / "repo"
    assert clone_repository(REF, destination) == "0123abcd"
    assert not (destination / ".git").exists()  # no git history is kept


def test_clone_uses_safe_git_options(monkeypatch, tmp_path):
    """SR-03 / R1 / R5: argument list only, symlinks off, https only, shallow, '--' before the URL."""
    git = FakeGit()
    monkeypatch.setattr(cloner, "run_process", git)
    clone_repository(REF, tmp_path / "repo")
    command, _ = git.calls[0]
    assert command[0] == cloner.GIT and Path(command[0]).is_absolute()
    assert "core.symlinks=false" in command
    assert "protocol.allow=never" in command and "protocol.https.allow=always" in command
    assert command[command.index("--depth") + 1] == "1"
    assert command[command.index("--") + 1] == "https://github.com/example/sample.git"


def test_clone_does_not_leak_environment_secrets(monkeypatch, tmp_path):
    """Only a fixed allow-list of environment variables reaches git."""
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "do-not-pass")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy:3128")
    git = FakeGit()
    monkeypatch.setattr(cloner, "run_process", git)
    clone_repository(REF, tmp_path / "repo")
    _, env = git.calls[0]
    assert "AWS_SECRET_ACCESS_KEY" not in env
    assert env["HTTPS_PROXY"] == "http://proxy:3128"
    assert env["GIT_TERMINAL_PROMPT"] == "0"


def test_clone_failure_gives_user_message(monkeypatch, tmp_path):
    monkeypatch.setattr(cloner, "run_process", FakeGit(clone_rc=128))
    with pytest.raises(FetchError, match="could not be cloned"):
        clone_repository(REF, tmp_path / "repo")


def test_clone_timeout_gives_user_message(monkeypatch, tmp_path):
    monkeypatch.setattr(cloner, "run_process", FakeGit(timeout=True))
    with pytest.raises(FetchError, match="took too long"):
        clone_repository(REF, tmp_path / "repo")


# --- test-file detection (decision table) ----------------------------------------

@pytest.mark.parametrize("path, is_test", [
    ("test.js", True), ("conftest.py", True), ("test_api.py", True), ("api_test.py", True),
    ("src/app.test.ts", True), ("src/app.spec.tsx", True), ("tests/helpers.py", True),
    ("src/__tests__/x.js", True), ("src/latest.py", False), ("src/contest.py", False), ("app.py", False),
])
def test_is_test_file_decision_table(path, is_test):
    assert _is_test_file(Path(path)) is is_test


# --- snapshot limits --------------------------------------------------------------

def test_total_size_limit_after_cloning(tmp_path, monkeypatch):
    """TC-05 second line of defence: the size is enforced again on disk."""
    monkeypatch.setattr(config, "MAX_REPO_SIZE_MB", 1)
    (tmp_path / "a.py").write_text("x = 1\n" * 100_000)
    (tmp_path / "b.py").write_text("y = 2\n" * 100_000)
    with pytest.raises(FetchError, match="larger than 1 MB"):
        build_snapshot(tmp_path)


def test_minified_files_are_skipped(tmp_path):
    (tmp_path / "bundle.min.js").write_text("var a=1;")
    (tmp_path / "app.js").write_text("export const a = 1;\n")
    snapshot = build_snapshot(tmp_path)
    assert [p.name for p in snapshot.js_files] == ["app.js"]
    assert snapshot.skipped_files == 1


def test_lines_of_code_ignore_blank_lines(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n\n\ny = 2\n")
    assert build_snapshot(tmp_path).loc == 2
