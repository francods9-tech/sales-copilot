import hmac
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, Response, jsonify, redirect, request, send_from_directory


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
WEB_DIR = ROOT / "web"
SCRIPTS = [ROOT / "scripts" / "panel_hoy_datos.py", ROOT / "scripts" / "panel_metricas_datos.py"]


def check_auth(header):
    user = os.environ.get("BASIC_AUTH_USER", "team")
    password = os.environ.get("BASIC_AUTH_PASSWORD")
    if not password:
        return False
    if not header or not header.startswith("Basic "):
        return False
    import base64

    try:
        decoded = base64.b64decode(header.split(" ", 1)[1]).decode("utf-8")
    except Exception:
        return False
    supplied_user, sep, supplied_password = decoded.partition(":")
    if not sep:
        return False
    return hmac.compare_digest(supplied_user, user) and hmac.compare_digest(supplied_password, password)


def require_auth():
    if check_auth(request.headers.get("Authorization")):
        return None
    return Response(
        "Auth required",
        401,
        {"WWW-Authenticate": 'Basic realm="Sales Copilot"'},
    )


def run_refresh():
    DATA_DIR.mkdir(exist_ok=True)
    results = []
    for script in SCRIPTS:
      proc = subprocess.run(
          [sys.executable, str(script)],
          cwd=ROOT,
          text=True,
          capture_output=True,
          timeout=180,
      )
      results.append({
          "script": script.name,
          "returncode": proc.returncode,
          "stdout": proc.stdout,
          "stderr": proc.stderr,
      })
      if proc.returncode != 0:
          return {
              "ok": False,
              "generated_at": datetime.now(timezone.utc).isoformat(),
              "results": results,
          }
    return {
        "ok": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
    }


def create_scheduler(app):
    interval = int(os.environ.get("REFRESH_INTERVAL_HOURS", "4"))
    scheduler = BackgroundScheduler(timezone="UTC")

    def scheduled_refresh():
        with app.app_context():
            app.config["LAST_REFRESH"] = app.config["REFRESH_RUNNER"]()

    scheduler.add_job(
        scheduled_refresh,
        "interval",
        hours=interval,
        id="refresh-panels",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler


def create_app(data_dir=DATA_DIR, web_dir=WEB_DIR, enable_scheduler=True):
    app = Flask(__name__)
    app.config["DATA_DIR"] = Path(data_dir)
    app.config["WEB_DIR"] = Path(web_dir)
    app.config["REFRESH_RUNNER"] = run_refresh
    app.config["LAST_REFRESH"] = None

    @app.get("/")
    def index():
        return redirect("/panel-hoy")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "last_refresh": app.config["LAST_REFRESH"]})

    @app.get("/panel-hoy")
    def panel_hoy():
        auth = require_auth()
        if auth:
            return auth
        return send_from_directory(app.config["WEB_DIR"], "panel_hoy.html")

    @app.get("/metricas")
    def metricas():
        auth = require_auth()
        if auth:
            return auth
        return send_from_directory(app.config["WEB_DIR"], "panel_metricas.html")

    @app.get("/theme.css")
    def theme():
        auth = require_auth()
        if auth:
            return auth
        return send_from_directory(app.config["WEB_DIR"], "theme.css")

    @app.get("/data/<path:filename>")
    def data_file(filename):
        auth = require_auth()
        if auth:
            return auth
        return send_from_directory(app.config["DATA_DIR"], filename)

    @app.post("/refresh")
    def refresh():
        auth = require_auth()
        if auth:
            return auth
        result = app.config["REFRESH_RUNNER"]()
        app.config["LAST_REFRESH"] = result
        status = 200 if result.get("ok") else 500
        return jsonify(result), status

    if enable_scheduler and not app.config.get("SCHEDULER"):
        app.config["SCHEDULER"] = create_scheduler(app)

    return app


app = create_app(
    enable_scheduler=(
        os.environ.get("DISABLE_SCHEDULER") != "1"
        and os.environ.get("BASIC_AUTH_PASSWORD") is not None
    )
)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
