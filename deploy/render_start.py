"""Supervisa los tres procesos de JARVIS que comparten el servicio Free."""
import os
import signal
import subprocess
import sys
from threading import Event

from psycopg.conninfo import conninfo_to_dict


def settings():
    env = os.environ.copy()
    for key in ("DATABASE_URL", "GROQ_API_KEY", "JARVIS_TOKEN", "OPENJARVIS_API_KEY"):
        if not env.get(key):
            raise RuntimeError(f"Falta el secreto {key} en el servicio.")
    try:
        conn = conninfo_to_dict(env["DATABASE_URL"])
    except Exception:
        raise RuntimeError("DATABASE_URL debe ser una conexión PostgreSQL válida.") from None
    if conn.get("sslmode") not in {"require", "verify-ca", "verify-full"}:
        raise RuntimeError("DATABASE_URL debe requerir TLS mediante sslmode.")
    env["JARVIS_ORIGIN"] = env.get("JARVIS_ORIGIN") or env.get("RENDER_EXTERNAL_URL", "")
    if not env["JARVIS_ORIGIN"]:
        raise RuntimeError("Configura JARVIS_ORIGIN o ejecuta en Render.")
    env["OPENJARVIS_URL"] = "http://127.0.0.1:8000"
    env["MICROSOFT_JARVIS_URL"] = "http://127.0.0.1:8004"
    env["JARVIS_PROVIDER_KEY"] = env["GROQ_API_KEY"]
    return env


def main():
    env = settings()
    stopping = Event()

    def stop(_signal, _frame):
        stopping.set()

    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, stop)

    specs = [
        ("OpenJarvis", "/opt/core/bin/python", "deploy.core:app", "127.0.0.1", "8000"),
        ("HuggingGPT", sys.executable, "jarvis.multimedia:app", "127.0.0.1", "8004"),
        ("Gateway", sys.executable, "jarvis.app:app", "0.0.0.0", env.get("PORT", "10000")),
    ]
    children = {}
    try:
        for name, python, target, address, port in specs:
            children[name] = subprocess.Popen(
                [python, "-m", "uvicorn", target, "--host", address, "--port", port,
                 "--ws-max-size", "16384" if name == "Gateway" else "16777216"], env=env)
        while not stopping.wait(0.35):
            for name, process in children.items():
                if process.poll() is not None:
                    print(f"{name} se detuvo con código {process.returncode}.", file=sys.stderr)
                    return 1
        return 0
    finally:
        for process in children.values():
            if process.poll() is None:
                process.terminate()
        for process in children.values():
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
