import os
import shutil
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Keep test databases and clones out of the real data directory.
_TEST_DATA = Path(tempfile.mkdtemp(prefix="qg-test-"))
os.environ["QG_DATA_DIR"] = str(_TEST_DATA)
os.environ["QG_STATIC_DIR"] = str(_TEST_DATA / "no-static")

FIXTURES = Path(__file__).parent / "fixtures"
PASSWORD = "correct-horse-battery"


@pytest.fixture(autouse=True)
def _reset_attempt_limits():
    """Login and sign-up limits live in memory; every test starts with a clean slate."""
    from app import auth

    auth.login_failures.clear()
    auth.registrations.clear()


def sign_up(client: TestClient, username: str = "alice", password: str = PASSWORD):
    return client.post("/api/auth/register", json={"username": username, "password": password})


@pytest.fixture
def make_client(tmp_path, sample_repo, copy_fetcher):
    """Fresh API clients that share one database; each keeps its own session cookie."""
    from app.db import Database
    from app.main import create_app

    app = create_app(db=Database(tmp_path / "api.sqlite3"), fetcher=copy_fetcher(sample_repo))
    clients: list[TestClient] = []

    def make() -> TestClient:
        test_client = TestClient(app)
        test_client.__enter__()
        clients.append(test_client)
        return test_client

    yield make
    for test_client in clients:
        test_client.__exit__(None, None, None)


@pytest.fixture
def client(make_client):
    """An API client signed in as 'alice'."""
    test_client = make_client()
    assert sign_up(test_client).status_code == 201
    return test_client


@pytest.fixture
def sample_repo(tmp_path: Path) -> Path:
    """A small repository with known problems (the 'planted issues' reference repo)."""
    root = tmp_path / "sample"
    shutil.copytree(FIXTURES / "sample_repo", root)
    return root


@pytest.fixture
def copy_fetcher():
    """Replaces the GitHub fetcher: copies a local fixture instead of cloning."""

    def make(source: Path):
        def fetch(_ref, destination: Path, _checkpoint=None) -> str:
            shutil.copytree(source, destination)
            return "0123456789abcdef"

        return fetch

    return make
