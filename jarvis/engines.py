import json
import os
from urllib.parse import quote

import httpx


class EngineError(Exception):
    pass


def endpoint(name, default=""):
    return os.getenv(name, default).rstrip("/")


def request_body(messages, max_tokens):
    return {
        "model": os.getenv("JARVIS_MODEL", "openai/gpt-oss-20b"),
        "messages": messages,
        "stream": True,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }


def openjarvis_headers():
    key = os.getenv("OPENJARVIS_API_KEY")
    return {"Authorization": f"Bearer {key}"} if key else {}


async def complete(messages, *, max_tokens=240):
    result = "".join([part async for part in chat(messages, max_tokens=max_tokens)])
    if not result.strip():
        raise EngineError("OpenJarvis devolvió una respuesta vacía.")
    return result


async def chat(messages, *, max_tokens=1200):
    url = endpoint("OPENJARVIS_URL", "http://127.0.0.1:8000")
    try:
        async with httpx.AsyncClient(timeout=45, trust_env=False) as client:
            async with client.stream("POST", url + "/v1/chat/completions",
                                     headers=openjarvis_headers(), json=request_body(messages, max_tokens)) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        return
                    choices = json.loads(data).get("choices") or []
                    if choices:
                        content = choices[0].get("delta", {}).get("content")
                        if isinstance(content, str) and content:
                            yield content
                raise EngineError("OpenJarvis cerró el flujo antes de completar la respuesta.")
    except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
        raise EngineError("Falló la conexión o la respuesta de OpenJarvis.") from exc


async def multimodal(body, prompt):
    url = endpoint("MICROSOFT_JARVIS_URL")
    if not url:
        raise EngineError("Microsoft JARVIS requiere un servicio configurado.")
    try:
        async with httpx.AsyncClient(timeout=120, trust_env=False) as client:
            response = await client.post(url + "/hugginggpt",
                headers={"Content-Type": "application/octet-stream", "X-Media-Prompt": quote(prompt)},
                content=body)
            if response.status_code == 422:
                raise ValueError("La imagen no es válida o supera el límite de píxeles.")
            response.raise_for_status()
            result = response.json()
            if not isinstance(result, dict) or not isinstance(result.get("message"), str):
                raise EngineError("Microsoft JARVIS no devolvió una respuesta de tarea válida.")
            commentary = result.get("interpretation")
            return {"message": result["message"][:16000],
                    "interpretation": commentary[:4000] if isinstance(commentary, str) else None,
                    "task": result.get("task"),
                    "model": result.get("model"), "result": result.get("result"),
                    "fallbacks": result.get("fallbacks", [])}
    except httpx.HTTPError as exc:
        raise EngineError("Falló la consulta a Microsoft JARVIS.") from exc


async def transcribe(body, extension, media_type):
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise EngineError("La transcripción requiere una clave Groq de plan gratuito.")
    try:
        async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
            response = await client.post("https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {key}"},
                data={"model": "whisper-large-v3-turbo", "language": "es"},
                files={"file": (f"voice.{extension}", body, media_type)})
            response.raise_for_status()
            transcript = response.json()["text"]
            if not isinstance(transcript, str):
                raise ValueError("Invalid transcript")
            return transcript.strip()
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise EngineError("La transcripción falló o alcanzó la cuota.") from exc
