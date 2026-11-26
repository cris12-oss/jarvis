import asyncio
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from jarvis import engines, research
from jarvis.app import app

# Token de prueba sin valor fuera de este proceso.
TOKEN = "local-contract-test-token-0123456789"
ORIGIN = "http://127.0.0.1:8080"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def runtime(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("JARVIS_DATABASE", str(tmp_path / "jarvis.sqlite3"))
    monkeypatch.setenv("JARVIS_TOKEN", TOKEN)
    monkeypatch.setenv("JARVIS_ORIGIN", ORIGIN)
    monkeypatch.delenv("MICROSOFT_JARVIS_URL", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)


def login(client):
    return client.websocket_connect("/ws", headers={"Origin": ORIGIN})


def test_security_boundaries(runtime):
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/history").status_code == 401
        assert client.get("/api/history", headers={**AUTH, "Origin": "https://example.com"}).status_code == 403
        assert "frame-ancestors 'none'" in client.get("/").headers["Content-Security-Policy"]
        assert client.get("/assets/.env").status_code == 404
        with pytest.raises(Exception) as unauthenticated:
            with login(client) as ws:
                ws.send_text("incorrecto")
                ws.receive_json()
        assert getattr(unauthenticated.value, "code", None) == 1008


def test_stream_persists_after_restart(runtime, monkeypatch):
    captured = []
    async def stream(messages):
        captured.append(messages)
        yield "Hola"
        yield ", Cristian."
    monkeypatch.setattr(engines, "chat", stream)
    with TestClient(app) as client:
        with login(client) as ws:
            ws.send_text(TOKEN)
            assert ws.receive_json()["type"] == "ready"
            ws.send_json({"type": "chat", "text": "Hola, Jarvis"})
            assert ws.receive_json() == {"type": "delta", "text": "Hola"}
            assert ws.receive_json()["text"] == ", Cristian."
            done = ws.receive_json()
            assert done["type"] == "done"
            assert 0 <= done["first_ms"] <= done["total_ms"]
    with TestClient(app) as client:
        history = client.get("/api/history", headers=AUTH).json()
        assert history == [{"role": "user", "content": "Hola, Jarvis"},
                           {"role": "assistant", "content": "Hola, Cristian."}]
        with login(client) as ws:
            ws.send_text(TOKEN)
            ws.receive_json()
            ws.send_json({"type": "chat", "text": "Continúa"})
            assert ws.receive_json()["type"] == "delta"
            assert ws.receive_json()["type"] == "delta"
            assert ws.receive_json()["type"] == "done"
        assert captured[1][1:-1] == history
        assert client.delete("/api/history", headers=AUTH).status_code == 204
        assert client.get("/api/history", headers=AUTH).json() == []


def test_interrupt_cancels_upstream_and_discards_partial_turn(runtime, monkeypatch):
    cancelled = []
    async def stream(_):
        try:
            yield "Inicio"
            await asyncio.sleep(20)
            yield "continuación"
        finally:
            cancelled.append(True)
    monkeypatch.setattr(engines, "chat", stream)
    with TestClient(app) as client:
        with login(client) as ws:
            ws.send_text(TOKEN)
            ws.receive_json()
            ws.send_json({"type": "chat", "text": "Prueba"})
            assert ws.receive_json()["text"] == "Inicio"
            ws.send_json({"type": "stop"})
            assert ws.receive_json()["type"] == "stopped"
        assert client.get("/api/history", headers=AUTH).json() == []
        assert cancelled == [True]


def test_word_output_and_input_limits(runtime):
    with TestClient(app) as client:
        response = client.post("/api/document", headers=AUTH, json={"title": "Informe", "text": "Párrafo"})
        assert response.status_code == 200
        with ZipFile(BytesIO(response.content)) as doc:
            assert b"Informe" in doc.read("word/document.xml")
            assert "Párrafo".encode() in doc.read("word/document.xml")
        assert client.post("/api/transcribe", headers={**AUTH, "Content-Type": "text/plain"},
                           content=b"bad").status_code == 415
        assert client.post("/api/image", headers={**AUTH, "Content-Type": "image/png"},
                           content=b"bad").status_code == 503
        assert client.post("/api/image", headers={**AUTH, "Content-Type": "image/png"},
                           content=b"0" * (6 * 1024 * 1024 + 1)).status_code == 413


def test_research_background_job(runtime, monkeypatch):
    async def stream(history, **options):
        assert "https://doi.org/10.1234/test" in history[-1]["content"]
        yield "Síntesis"
    async def search(_):
        return [{"title": "Artículo", "url": "https://doi.org/10.1234/test", "abstract": ""}]
    monkeypatch.setattr(engines, "chat", stream)
    monkeypatch.setattr(research, "search", search)
    with TestClient(app) as client:
        submitted = client.post("/api/tasks", headers=AUTH,
                                json={"mode": "research", "prompt": "Investiga un tema"})
        assert submitted.status_code == 202
        import time
        for _ in range(45):
            tasks = client.get("/api/tasks", headers=AUTH).json()
            if tasks[0]["status"] in {"done", "failed"}:
                break
            time.sleep(0.1)
        assert tasks[0]["id"] == submitted.json()["id"]
        assert tasks[0]["status"] == "done"
        assert "https://doi.org/10.1234/test" in tasks[0]["result"]
