"""Port restringido de las cuatro etapas de Microsoft JARVIS (HuggingGPT).

Utiliza las plantillas de planificación, selección y síntesis de la revisión
7624cf388b47334ff8a0868e7d862dde18cfda86, distribuida bajo MIT.
"""
import asyncio
import json
import os
from io import BytesIO
from pathlib import Path

import numpy as np
import yaml
from fastapi import FastAPI, HTTPException, Request
from PIL import Image, ImageOps, UnidentifiedImageError

from . import engines

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
Image.MAX_IMAGE_PIXELS = 16_000_000
PROMPTS = Path(__file__).parent / "hugginggpt-prompts.yaml"
ALLOWED = {"image-classification", "image-to-text"}
MODELS = [
    {"id": "pillow-image-stats", "description": "Image dimensions, format and dominant RGB colors."},
    {"id": "pillow-image-light", "description": "Image orientation, brightness and contrast."},
]


async def llm(stage, context):
    templates = yaml.safe_load(PROMPTS.read_text(encoding="utf-8"))
    system = templates["tprompt"][stage]
    limits = {"parse_task": 120, "choose_model": 80, "response_results": 180}
    if stage == "parse_task":
        system = system.split("The task MUST", 1)[0]
    user = json.dumps(context, ensure_ascii=False)
    return await engines.complete([{"role": "system", "content": system},
                                   {"role": "user", "content": user}], max_tokens=limits[stage])


def json_object(text, opening, closing):
    start, end = text.find(opening), text.rfind(closing)
    if start < 0 or end < start:
        raise ValueError("Respuesta estructurada ausente")
    return json.loads(text[start:end + 1])


def inspect_image(body, model):
    with Image.open(BytesIO(body), formats=["PNG", "JPEG", "WEBP"]) as original:
        if original.width * original.height > Image.MAX_IMAGE_PIXELS:
            raise ValueError("La imagen supera el límite de píxeles.")
        fmt = original.format
        img = ImageOps.exif_transpose(original).convert("RGB")
        width, height = img.size
        img.thumbnail((192, 192))
        if model == "pillow-image-light":
            gray = np.asarray(img.convert("L"), dtype=np.float64)
            return {"width": width, "height": height, "mean_luminance_0_255": round(float(gray.mean()), 2),
                    "luminance_stddev": round(float(gray.std()), 2)}
        indexed = img.quantize(colors=5)
        counts = indexed.getcolors() or []
        palette = indexed.getpalette()
        colors = [palette[index * 3:index * 3 + 3] for _, index in sorted(counts, reverse=True)]
        return {"width": width, "height": height, "format": fmt, "dominant_rgb": colors}


def describe_image(result):
    dimensions = f"La imagen mide {result['width']} × {result['height']} píxeles."
    if "dominant_rgb" in result:
        colors = ", ".join("#{:02X}{:02X}{:02X}".format(*rgb) for rgb in result["dominant_rgb"])
        return f"{dimensions} Formato {result['format']}. Colores predominantes: {colors}."
    return (f"{dimensions} Brillo medio {result['mean_luminance_0_255']}/255. "
            f"Desviación del brillo {result['luminance_stddev']}/255.")


@app.get("/__jarvis_health__")
async def health():
    return {"status": "ok"}


@app.post("/hugginggpt")
async def hugginggpt(request: Request):
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Adjunta una imagen PNG, JPG o WebP.")
    from urllib.parse import unquote
    prompt = unquote(request.headers.get("x-media-prompt", ""))[:500]
    data = bytearray()
    async for fragment in request.stream():
        if len(data) + len(fragment) > 6 * 1024 * 1024:
            raise HTTPException(413, "La imagen supera 6 MiB.")
        data.extend(fragment)

    try:
        checked = await asyncio.to_thread(inspect_image, bytes(data), "pillow-image-stats")
    except (OSError, ValueError, Image.DecompressionBombError, UnidentifiedImageError) as exc:
        raise HTTPException(422, "Imagen inválida o demasiado grande.") from exc

    try:
        async with asyncio.timeout(100):
            raw_plan = await llm("parse_task", {"input": prompt or "Inspect the uploaded image",
                "resources": {"image": "uploaded-image"}, "allowed_tasks": sorted(ALLOWED),
                "instruction": "Return a JSON array with one task for the uploaded image."})
            fallbacks = []
            try:
                plan = json_object(raw_plan, "[", "]")
            except ValueError:
                plan = []
            selected = next((task["task"] for task in plan
                if isinstance(task, dict) and task.get("task") in ALLOWED), None)
            if selected is None:
                selected = "image-to-text"
                fallbacks.append("plan")
            raw_model = await llm("choose_model", {"input": prompt, "task": selected,
                "metas": MODELS, "instruction": "Return one JSON object with id and reason."})
            try:
                model = json_object(raw_model, "{", "}").get("id")
            except ValueError:
                model = None
            if model not in {item["id"] for item in MODELS}:
                model = "pillow-image-stats"
                fallbacks.append("model")
            result = checked if model == "pillow-image-stats" else await asyncio.to_thread(
                inspect_image, bytes(data), model)
            interpretation = await llm("response_results", {"input": prompt, "processes": result,
                "instruction": "Describe estas mediciones en español e incluye el ancho y el alto. No infieras objetos ni texto."})
            if not all(str(result[dimension]) in interpretation for dimension in ("width", "height")):
                interpretation = None
                fallbacks.append("summary")
        return {"message": describe_image(result), "interpretation": interpretation,
                "task": selected, "model": model, "result": result, "fallbacks": fallbacks}
    except (engines.EngineError, ValueError, TypeError, AttributeError, TimeoutError) as exc:
        raise HTTPException(502, "El motor no completó las etapas de HuggingGPT.") from exc
