"""Inicia el servidor de OpenJarvis con un proveedor compatible explícito."""
import os
from urllib.parse import urlsplit

from openjarvis.engine.openai_compat_engines import OpenAICompatEngine, normalize_openai_base_url
from openjarvis.server.app import create_app


def build():
    base = os.getenv("JARVIS_PROVIDER_URL", "https://api.groq.com/openai/v1")
    upstream = urlsplit(base)
    local = upstream.hostname in {"localhost", "127.0.0.1", "::1", "inference"}
    if upstream.scheme != "https" and not (local and upstream.scheme == "http"):
        raise RuntimeError("El proveedor debe usar HTTPS o un servidor local.")
    key = os.getenv("OPENJARVIS_API_KEY", "")
    if len(key) < 32:
        raise RuntimeError("Configura OPENJARVIS_API_KEY con al menos 32 caracteres.")
    provider_key = os.getenv("JARVIS_PROVIDER_KEY") or None
    if not provider_key and not local:
        raise RuntimeError("El proveedor remoto requiere una clave.")
    engine = OpenAICompatEngine(normalize_openai_base_url(base), api_key=provider_key, timeout=45)
    return create_app(engine, os.getenv("JARVIS_MODEL", "openai/gpt-oss-20b"),
                      engine_name="openai-compat", api_key=key)


app = build()
