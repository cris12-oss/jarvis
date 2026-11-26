"""Voz local opcional. Carga los modelos bajo demanda."""
import os
from functools import lru_cache
from io import BytesIO
from threading import Lock
import wave

_model_lock = Lock()


@lru_cache(maxsize=1)
def whisper(model_path):
    from faster_whisper import WhisperModel
    return WhisperModel(model_path, device="cpu", compute_type="int8", local_files_only=True)


def transcribe(body):
    import av
    import numpy as np

    with _model_lock:
        collector = []
        count = 0
        resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
        with av.open(BytesIO(body), mode="r") as media:
            if not media.streams.audio:
                raise ValueError("El archivo no contiene audio.")
            for frame in media.decode(audio=0):
                for sample in resampler.resample(frame):
                    count += sample.samples
                    if count > 120 * 16000:
                        raise ValueError("El audio supera dos minutos.")
                    collector.append(sample.to_ndarray().reshape(-1))
        if not collector:
            raise ValueError("La pista de audio está vacía.")
        samples = np.concatenate(collector).astype(np.float32) / 32768.0
        model = whisper(os.environ["JARVIS_WHISPER_MODEL"])
        segments, _ = model.transcribe(samples, language="es", beam_size=1)
        return " ".join(segment.text.strip() for segment in segments).strip()


@lru_cache(maxsize=1)
def piper(voice_path):
    from piper import PiperVoice
    return PiperVoice.load(voice_path)


def synthesize(text):
    output = BytesIO()
    with _model_lock, wave.open(output, "wb") as wav:
        piper(os.environ["JARVIS_PIPER_VOICE"]).synthesize_wav(text, wav)
    return output.getvalue()
