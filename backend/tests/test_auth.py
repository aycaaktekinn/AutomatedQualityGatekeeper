"""User accounts: sign-up, sign-in, sessions and per-user isolation of analyses (TC-11)."""

from datetime import UTC, datetime, timedelta

import pytest
from conftest import PASSWORD, sign_up

from app import auth, config

URL = "https://github.com/example/sample"
UNKNOWN = "00000000-0000-0000-0000-000000000000"


def login(client, username="alice", password=PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def submit(client, url=URL):
    return client.post("/api/analyses", json={"repo_url": url})


@pytest.fixture
def bob(make_client):
    test_client = make_client()
    assert sign_up(test_client, "bob").status_code == 201
    return test_client


# --- sign-up, sign-in, sign-out -------------------------------------------
def test_register_signs_in_with_http_only_cookie(make_client):
    client = make_client()
    response = sign_up(client)
    assert response.status_code == 201
    assert response.json()["username"] == "alice"
    cookie = response.headers["set-cookie"]
    assert auth.COOKIE_NAME in cookie and "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    assert client.get("/api/auth/me").json()["username"] == "alice"


def test_username_is_unique_ignoring_case(client, make_client):
    assert sign_up(make_client(), "ALICE").status_code == 409


@pytest.mark.parametrize("username,password", [
    ("al", PASSWORD),                 # too short
    ("alice smith", PASSWORD),        # space not allowed
    ("<script>", PASSWORD),           # markup not allowed
    ("alice", "short"),               # password under 8 characters
])
def test_invalid_registration_is_rejected(make_client, username, password):
    assert sign_up(make_client(), username, password).status_code == 422


def test_password_is_stored_hashed(client):
    stored = client.app.state.db.get_user_by_username("alice")["password_hash"]
    assert PASSWORD not in stored and stored.startswith("scrypt$")
    assert auth.verify_password(PASSWORD, stored)
    assert not auth.verify_password("wrong-password", stored)


def test_malformed_hash_never_verifies():
    assert not auth.verify_password(PASSWORD, "not-a-hash")
    assert not auth.verify_password(PASSWORD, "md5$1$1$1$00$00")


def test_login_with_correct_password(client, make_client):
    other = make_client()
    response = login(other)
    assert response.status_code == 200
    assert other.get("/api/auth/me").json()["username"] == "alice"


@pytest.mark.parametrize("username,password", [("alice", "wrong-password"), ("nobody", PASSWORD)])
def test_wrong_credentials_get_the_same_answer(client, make_client, username, password):
    """Unknown user and wrong password are indistinguishable."""
    response = login(make_client(), username, password)
    assert response.status_code == 401
    assert response.json()["detail"] == "Wrong username or password."


def test_logout_ends_the_session(client):
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/analyses").status_code == 401


def test_expired_session_is_rejected(client):
    db = client.app.state.db
    past = (datetime.now(UTC) - timedelta(minutes=1)).isoformat(timespec="seconds")
    with db._connect() as conn:
        conn.execute("UPDATE sessions SET expires_at = ?", (past,))
    assert client.get("/api/auth/me").status_code == 401


def test_forged_cookie_is_rejected(make_client):
    client = make_client()
    client.cookies.set(auth.COOKIE_NAME, "forged-token")
    assert client.get("/api/auth/me").status_code == 401


# --- every analysis endpoint needs a session --------------------------------
@pytest.mark.parametrize("method,path", [
    ("get", "/api/analyses"),
    ("post", "/api/analyses"),
    ("get", f"/api/analyses/{UNKNOWN}"),
    ("get", f"/api/analyses/{UNKNOWN}/history"),
    ("get", f"/api/analyses/{UNKNOWN}/findings"),
    ("post", f"/api/analyses/{UNKNOWN}/cancel"),
    ("delete", f"/api/analyses/{UNKNOWN}"),
])
def test_analysis_endpoints_require_sign_in(make_client, method, path):
    client = make_client()
    kwargs = {"json": {"repo_url": URL}} if method == "post" else {}
    assert getattr(client, method)(path, **kwargs).status_code == 401


def test_health_stays_public(make_client):
    assert make_client().get("/api/health").status_code == 200


# --- isolation between users (TC-11) ----------------------------------------
def test_users_see_only_their_own_analyses(client, bob):
    analysis_id = submit(client).json()["id"]
    assert [a["id"] for a in client.get("/api/analyses").json()] == [analysis_id]
    assert bob.get("/api/analyses").json() == []


@pytest.mark.parametrize("method,suffix", [
    ("get", ""), ("get", "/history"), ("get", "/findings"), ("post", "/cancel"), ("delete", ""),
])
def test_foreign_analysis_looks_like_a_missing_one(client, bob, method, suffix):
    analysis_id = submit(client).json()["id"]
    response = getattr(bob, method)(f"/api/analyses/{analysis_id}{suffix}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Analysis not found."
    assert client.get(f"/api/analyses/{analysis_id}").status_code == 200  # still there for its owner


def test_history_only_counts_own_runs(client, bob):
    first = submit(client).json()["id"]
    submit(bob)
    assert len(client.get(f"/api/analyses/{first}/history").json()) == 1


def test_analyses_from_before_accounts_are_hidden(client):
    """Rows without an owner (created before v0.3) are visible to nobody."""
    legacy = client.app.state.db.create_analysis(URL, "old-client")
    assert client.get(f"/api/analyses/{legacy}").status_code == 404
    assert client.get("/api/analyses").json() == []


def test_rate_limit_is_per_user(client, bob):
    """SR-05: one user's limit does not block another user."""
    for _ in range(config.MAX_ANALYSES_PER_HOUR):
        assert submit(client).status_code == 202
    assert submit(client).status_code == 429
    assert submit(bob).status_code == 202


# --- abuse limits ---------------------------------------------------------
def test_repeated_failed_logins_are_throttled(client, make_client):
    attacker = make_client()
    for _ in range(config.MAX_LOGIN_FAILURES):
        assert login(attacker, password="wrong-password").status_code == 401
    assert login(attacker).status_code == 429  # even the right password waits


def test_registrations_per_address_are_limited(make_client):
    for i in range(config.MAX_REGISTRATIONS_PER_HOUR):
        assert sign_up(make_client(), f"user{i}").status_code == 201
    assert sign_up(make_client(), "one-more").status_code == 429


def test_sign_up_can_be_disabled(make_client, monkeypatch):
    monkeypatch.setattr(config, "ALLOW_SIGNUP", False)
    assert sign_up(make_client()).status_code == 403
