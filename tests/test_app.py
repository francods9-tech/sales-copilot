import base64
import json
from pathlib import Path

import pytest

from app import create_app


def auth_header(user="team", password="secret"):
    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}"}


@pytest.fixture()
def app(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    web_dir = tmp_path / "web"
    data_dir.mkdir()
    web_dir.mkdir()
    (data_dir / "panel_hoy.json").write_text(json.dumps({"ok": True}), encoding="utf-8")
    (data_dir / "panel_metricas.json").write_text(json.dumps({"ok": True}), encoding="utf-8")
    (web_dir / "panel_hoy.html").write_text("<h1>Panel Hoy</h1>", encoding="utf-8")
    (web_dir / "panel_metricas.html").write_text("<h1>Metricas</h1>", encoding="utf-8")
    (web_dir / "theme.css").write_text("body{}", encoding="utf-8")
    monkeypatch.setenv("BASIC_AUTH_USER", "team")
    monkeypatch.setenv("BASIC_AUTH_PASSWORD", "secret")
    return create_app(data_dir=data_dir, web_dir=web_dir, enable_scheduler=False)


def test_health_is_public(app):
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_panel_requires_basic_auth(app):
    client = app.test_client()
    response = client.get("/panel-hoy")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == 'Basic realm="Sales Copilot"'


def test_panel_serves_html_with_auth(app):
    client = app.test_client()
    response = client.get("/panel-hoy", headers=auth_header())
    assert response.status_code == 200
    assert b"Panel Hoy" in response.data


def test_metricas_serves_html_with_auth(app):
    client = app.test_client()
    response = client.get("/metricas", headers=auth_header())
    assert response.status_code == 200
    assert b"Metricas" in response.data


def test_data_json_requires_auth(app):
    client = app.test_client()
    assert client.get("/data/panel_hoy.json").status_code == 401
    response = client.get("/data/panel_hoy.json", headers=auth_header())
    assert response.status_code == 200
    assert response.get_json() == {"ok": True}


def test_refresh_requires_post_and_auth(app):
    client = app.test_client()
    assert client.get("/refresh", headers=auth_header()).status_code == 405
    assert client.post("/refresh").status_code == 401


def test_refresh_runs_configured_runner(app):
    calls = []
    app.config["REFRESH_RUNNER"] = lambda: calls.append("ran") or {"ok": True}
    client = app.test_client()
    response = client.post("/refresh", headers=auth_header())
    assert response.status_code == 200
    assert response.get_json()["ok"] is True
    assert calls == ["ran"]


def test_root_redirects_to_panel(app):
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"] == "/panel-hoy"
