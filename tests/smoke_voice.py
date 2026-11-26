"""Valida TTS, ASR y extracción de la pista de un MP4 en la API real."""
import json
import os
import time
import wave
from io import BytesIO
from pathlib import Path

import av
import httpx
import numpy as np

TOKEN = os.environ["JARVIS_TOKEN"]
ORIGIN = os.getenv("JARVIS_ORIGIN", "http://127.0.0.1:8080")
PHRASE = "Hola, Jarvis. Esta es una prueba de voz en español."


def video_clip(wav_bytes):
    result = BytesIO()
    with wave.open(BytesIO(wav_bytes), "rb") as wav:
        assert wav.getnchannels() == 1 and wav.getsampwidth() == 2
        rate = wav.getframerate()
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    with av.open(result, mode="w", format="mp4") as file:
        audio = file.add_stream("aac", rate=rate)
        audio.layout = "mono"
        video = file.add_stream("mpeg4", rate=12)
        video.width, video.height = 160, 90
        video.pix_fmt = "yuv420p"
        frame = av.AudioFrame.from_ndarray(samples.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate = rate
        for packet in audio.encode(frame) + audio.encode():
            file.mux(packet)
        for _ in range(round(len(samples) / rate * 12)):
            picture = av.VideoFrame.from_ndarray(np.zeros((90, 160, 3), dtype=np.uint8), format="rgb24")
            for packet in video.encode(picture):
                file.mux(packet)
        for packet in video.encode():
            file.mux(packet)
    return result.getvalue()


with httpx.Client(base_url=ORIGIN, headers={"Authorization": "Bearer " + TOKEN}, timeout=90, trust_env=False) as client:
    start = time.perf_counter()
    wav = client.post("/api/speak", json={"text": PHRASE}).raise_for_status()
    tts_ms = round((time.perf_counter() - start) * 1000)
    assert wav.headers["content-type"] == "audio/wav"
    with wave.open(BytesIO(wav.content), "rb") as f:
        duration = f.getnframes() / f.getframerate()
        assert 1 < duration < 10
    files = {"audio/wav": wav.content, "video/mp4": video_clip(wav.content)}
    evidence = {"synthesis": {"phrase": PHRASE, "wav_bytes": len(wav.content),
                              "audio_seconds": round(duration, 3), "total_ms": tts_ms}}
    for fmt, data in files.items():
        start = time.perf_counter()
        response = client.post("/api/transcribe", content=data, headers={"Content-Type": fmt}).raise_for_status()
        result = response.json()["text"]
        evidence[fmt] = {"text": result, "total_ms": round((time.perf_counter() - start) * 1000),
                         "jarvis_exact": "jarvis" in result.lower(), "spanish_detected": "espa" in result.lower()}
        assert "prueba" in result.lower() and "espa" in result.lower()
    if sample := os.getenv("JARVIS_SAVE_WAV"):
        Path(sample).write_bytes(wav.content)
    print(json.dumps(evidence, ensure_ascii=True, indent=2))
