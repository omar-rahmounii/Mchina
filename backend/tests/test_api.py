import redis as redis_lib

import config
import main


def _register_and_login(client, email="user@example.com", password="StrongPassword123!", phone="+212600000001"):
    reg = client.post(
        "/register",
        json={
            "email": email,
            "password": password,
            "first_name": "Test",
            "last_name": "User",
            "phone": phone,
        },
    )
    assert reg.status_code == 200, reg.text
    login = client.post("/login", data={"username": email, "password": password})
    assert login.status_code == 200, login.text
    return reg.json(), login


def test_root_and_health_endpoints(client):
    root = client.get("/")
    assert root.status_code == 200
    assert root.json() == {"message": "Mchina API is working!"}

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}


def test_ready_reports_connected_when_redis_ok(client, monkeypatch):
    class _FakeRedis:
        def ping(self):
            return True

    monkeypatch.setattr(main, "get_redis", lambda: _FakeRedis())
    resp = client.get("/ready")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ready", "database": "connected", "redis": "connected"}


def test_ready_reports_degraded_when_redis_down(client, monkeypatch):
    class _DownRedis:
        def ping(self):
            raise redis_lib.ConnectionError("redis down")

    monkeypatch.setattr(main, "get_redis", lambda: _DownRedis())
    resp = client.get("/ready")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ready", "database": "connected", "redis": "degraded"}


def test_ready_returns_503_when_database_fails(client):
    class _BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise RuntimeError("db unreachable")

    def _override_db():
        yield _BrokenSession()

    main.app.dependency_overrides[main.get_db] = _override_db
    try:
        resp = client.get("/ready")
    finally:
        main.app.dependency_overrides.clear()

    assert resp.status_code == 503
    assert resp.json()["status"] == "not_ready"
    assert resp.json()["database"] == "unreachable"


def test_allowed_origins_are_trimmed():
    assert config.settings.allowed_origins_list == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_cities_endpoint(client):
    resp = client.get("/cities")
    assert resp.status_code == 200
    data = resp.json()
    assert "Casablanca" in data
    assert "Rabat" in data


def test_auth_flow_register_duplicate_login_me_and_logout(client):
    assert client.get("/me").status_code == 401

    _register_and_login(client)

    # Duplicate registration fails with 400
    dup = client.post(
        "/register",
        json={"email": "user@example.com", "password": "OtherPassword123!", "phone": "+212600000002"},
    )
    assert dup.status_code == 400

    # Wrong password fails with 400
    bad_login = client.post("/login", data={"username": "user@example.com", "password": "wrong"})
    assert bad_login.status_code == 400

    # Re-login and verify /me
    ok_login = client.post("/login", data={"username": "user@example.com", "password": "StrongPassword123!"})
    assert ok_login.status_code == 200
    assert "access_token" in ok_login.cookies

    me = client.get("/me")
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"
    assert me.json()["is_pro"] is False
    assert me.json()["is_admin"] is False

    # Non-admin denied on /admin/users
    assert client.get("/admin/users").status_code == 403

    # Logout clears cookie
    logout = client.post("/logout")
    assert logout.status_code == 200


def test_path_requires_auth_and_returns_route(client):
    assert client.post("/path", json={"start": "Casablanca", "goal": "Rabat"}).status_code == 401

    _register_and_login(client)
    resp = client.post("/path", json={"start": "Casablanca", "goal": "Rabat"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["path"][0] == "Casablanca"
    assert data["path"][-1] == "Rabat"
    assert data["distance"] > 0


def test_pro_search_and_public_searches_redis_fallback(client, monkeypatch):
    _register_and_login(client)

    # Free user blocked from Pro endpoints
    assert client.get("/public-searches?window=1h").status_code == 403
    assert (
        client.post(
            "/search",
            json={
                "start_city": "Casablanca",
                "goal_city": "Rabat",
                "path": ["Casablanca", "Rabat"],
                "distance": 87.0,
                "is_public": True,
            },
        ).status_code
        == 403
    )

    # Upgrade to Pro (existing simulated subscription flow)
    sub = client.post("/subscribe")
    assert sub.status_code == 200
    assert sub.json()["is_pro"] is True

    save = client.post(
        "/search",
        json={
            "start_city": "Casablanca",
            "goal_city": "Rabat",
            "path": ["Casablanca", "Rabat"],
            "distance": 87.0,
            "is_public": True,
            "comment": "Leaving at 09:00",
        },
    )
    assert save.status_code == 200

    # Simulate Redis outage -> /public-searches must gracefully fall back to DB
    class _DownRedis:
        def get(self, _key):
            raise redis_lib.ConnectionError("redis down")

    monkeypatch.setattr(main, "get_redis", lambda: _DownRedis())
    pub = client.get("/public-searches?window=1h")
    assert pub.status_code == 200
    rows = pub.json()
    assert len(rows) == 1
    assert rows[0]["start_city"] == "Casablanca"
    assert rows[0]["goal_city"] == "Rabat"


def test_metrics_endpoint_exposes_prometheus_metrics(client):
    # Trigger a tracked endpoint first so http_requests_total is populated
    assert client.get("/cities").status_code == 200
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers.get("content-type", "")
    assert "http_requests_total" in resp.text
    assert 'status="200"' in resp.text
