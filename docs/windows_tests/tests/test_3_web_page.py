"""3. The Streamlit web page."""

import os
import socket
import subprocess
import time
import urllib.request

import pytest
from conftest import ROOT, settings
from streamlit.testing.v1 import AppTest

APP = str(ROOT / "frontend" / "app.py")


@pytest.fixture(autouse=True)
def from_project_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def test_page_loads():
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "Agriculture Query"
    assert {"Look up", "Compare", "Explore a trend", "Rank countries"} <= {b.label for b in app.button}


def test_api_key_never_shown_on_page():
    app = AppTest.from_file(APP, default_timeout=30).run()
    key = settings().get("CODEX_DB_MODEL_API_KEY", "not-set")
    assert all(not t.value for t in app.text_input if t.label == "API key")
    assert key not in str([e.value for e in [*app.markdown, *app.caption]])


@pytest.mark.llm
def test_example_button_shows_answer_table():
    app = AppTest.from_file(APP, default_timeout=300).run()
    next(b for b in app.button if b.label == "Look up").click().run()
    assert len(app.dataframe) == 1 and app.dataframe[0].value.iloc[0]["unit"] == "t"


def test_server_starts_and_is_only_reachable_from_this_pc():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**os.environ, "STREAMLIT_SERVER_PORT": str(port), "STREAMLIT_SERVER_HEADLESS": "true"}
    server = subprocess.Popen([str(ROOT / ".venv/Scripts/codex-db.exe"), "--ui"], cwd=ROOT, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                ok = urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2).status == 200
                break
            except OSError:
                time.sleep(1)
        assert ok
        lan_ip = socket.gethostbyname(socket.gethostname())
        with socket.socket() as s:
            s.settimeout(2)
            assert lan_ip == "127.0.0.1" or s.connect_ex((lan_ip, port)) != 0
    finally:
        subprocess.run(["taskkill", "/PID", str(server.pid), "/T", "/F"], capture_output=True)
