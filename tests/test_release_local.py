"""Release checks using a private copy of the application and a fresh SQLite file."""
import os
import sys
import subprocess
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


class LocalRelease(unittest.TestCase):
    def test_empty_database_and_http_boundary(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for source in ROOT.glob("*.py"):
                copy2(source, folder)
            copytree(ROOT / "web", folder / "web")
            env = {**os.environ, "PYTHONUTF8": "1"}
            env.pop("DEEPSEEK_API_KEY", None)
            env.pop("JOBPILOT_LOCAL_PASSWORD", None)
            subprocess.run([sys.executable, "-c", CHECK_EMPTY], cwd=folder, env=env, check=True)


CHECK_EMPTY = """
import os
import secrets
import sqlite3
from fastapi.testclient import TestClient
from init_db import initialize

initialize()
initialize()
with sqlite3.connect("jobpilot.db") as db:
    assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []

from app import app
with TestClient(app, base_url="http://127.0.0.1:8000") as client:
    assert client.get("/api/stats").status_code == 503
    password = secrets.token_urlsafe(32)
    os.environ["JOBPILOT_LOCAL_PASSWORD"] = password
    assert client.get("/api/stats").status_code == 401
    client.auth = ("jobpilot", password)
    assert client.get("/api/stats", headers={"Origin": "http://example.invalid"}).status_code == 403
    assert client.get("/api/stats", headers={"Host": "example.invalid"}).status_code == 403
    assert client.get("/").status_code == 200
    assert client.get("/static/chat.js").status_code == 200
    assert set(client.get("/api/stats").json().values()) == {0}
    assert client.get("/api/posts").json()["items"] == []
    assert client.get("/api/posts/1").status_code == 404
    assert client.post("/api/chat", json={"question": ""}).status_code == 422
    assert client.post("/api/chat", json={"question": "你好"}).status_code == 503
    marker = secrets.token_urlsafe(36)
    os.environ["DEEPSEEK_API_KEY"] = marker
    for path in ["/", "/static/chat.js", "/openapi.json", "/api/stats"]:
        data = client.get(path)
        assert marker not in data.text and password not in data.text
    assert client.delete("/api/sessions/unknown").status_code == 204
"""
