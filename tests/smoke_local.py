"""Prueba de caja negra contra la pila en ejecución. No contiene llaves."""
import argparse
import json
import os
import time
from io import BytesIO
from urllib.parse import urlsplit
from zipfile import ZipFile

import httpx
import websocket
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("--origin", default="http://127.0.0.1:8080")
args = parser.parse_args()
origin = args.origin.rstrip("/")
token = os.environ["JARVIS_TOKEN"]
ws_url = ("wss" if urlsplit(origin).scheme == "https" else "ws") + "://" + urlsplit(origin).netloc + "/ws"
checks = {}


def record(name, action):
    try:
        checks[name] = {"status": "pass", "evidence": action()}
    except Exception as exc:
        checks[name] = {"status": "fail", "error": str(exc)[:250]}


def open_socket():
    sock = websocket.create_connection(ws_url, origin=origin, timeout=75)
    sock.send(token)
    assert json.loads(sock.recv())["type"] == "ready"
    return sock


def ask(prompt, cancel=False):
    ws = open_socket()
    start = time.perf_counter()
    try:
        ws.send(json.dumps({"type": "chat", "text": prompt}, ensure_ascii=False))
        chunks = []
        stopped_sent = False
        while True:
            event = json.loads(ws.recv())
            if event["type"] == "delta":
                chunks.append(event["text"])
                if cancel and not stopped_sent:
                    ws.send(json.dumps({"type": "stop"}))
                    stopped_sent = True
            elif event["type"] == "stopped":
                return {"event": "stopped", "chunks_received": len(chunks)}
            elif event["type"] == "done":
                assert not cancel, "El modelo completó antes de interrumpirse."
                return {**event, "chunks": len(chunks), "answer": "".join(chunks),
                        "round_trip_ms": round((time.perf_counter() - start) * 1000)}
            else:
                raise RuntimeError(event.get("text", "Evento no esperado"))
    finally:
        ws.close()


with httpx.Client(base_url=origin, timeout=120, trust_env=False) as client:
    headers = {"Authorization": "Bearer " + token}

    def security():
        assert client.get("/api/history").status_code == 401
        assert client.get("/api/history", headers={**headers, "Origin": "https://example.com"}).status_code == 403
        assert client.get("/api/status", headers=headers).status_code == 200
        return {"unauthenticated": 401, "foreign_origin": 403, "services": client.get("/api/status", headers=headers).json()}

    def memory():
        reply = client.get("/api/history", headers=headers).raise_for_status().json()
        assert any(item["role"] == "user" and "Suma dos más dos" in item["content"] for item in reply)
        return {"visible_in_new_http_session": True, "last_two_roles": [item["role"] for item in reply[-2:]]}

    def image():
        sample = BytesIO()
        Image.new("RGB", (144, 64), (205, 24, 36)).save(sample, format="PNG")
        response = client.post("/api/image", headers={**headers, "Content-Type": "image/png"},
                               content=sample.getvalue())
        result = response.raise_for_status().json()
        assert result["result"]["width"] == 144
        assert result["result"]["height"] == 64
        return result

    def document():
        response = client.post("/api/document", headers=headers, json={"title": "Validación",
            "text": "Informe generado en una prueba real."}).raise_for_status()
        with ZipFile(BytesIO(response.content)) as archive:
            assert b"Informe generado" in archive.read("word/document.xml")
        return {"bytes": len(response.content), "word_xml_verified": True}

    def task():
        response = client.post("/api/tasks", headers=headers, json={"mode": "research",
            "prompt": "transformer attention Is All You Need Vaswani"}).raise_for_status()
        task_id = response.json()["id"]
        start = time.perf_counter()
        for _ in range(70):
            time.sleep(1)
            tasks = client.get("/api/tasks", headers=headers).raise_for_status().json()
            current = next(task for task in tasks if task["id"] == task_id)
            if current["status"] == "failed":
                raise RuntimeError(current["result"])
            if current["status"] == "done":
                assert "https://doi.org/" in current["result"]
                return {"duration_seconds": round(time.perf_counter() - start, 1),
                        "result": current["result"][:3000]}
        raise TimeoutError("La tarea sigue pendiente.")

    record("security", security)
    record("chat", lambda: ask("Suma dos más dos y responde en una frase en español."))
    if checks["chat"]["status"] == "pass":
        import re
        answer = checks["chat"]["evidence"]["answer"]
        checks["chat"]["evidence"]["arithmetic_correct"] = bool(re.search(r"\b(?:cuatro|4)\b", answer.lower()))
    record("interruption", lambda: ask("Escribe una historia extensa de 500 palabras sobre un jardín.", True))
    record("memory", memory)
    record("image", image)
    record("word", document)
    record("research_background", task)

print(json.dumps(checks, indent=2, ensure_ascii=True))
raise SystemExit(1 if any(item["status"] == "fail" for item in checks.values()) else 0)
