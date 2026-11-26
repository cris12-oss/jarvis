# Auditoría de repositorios

Las versiones y licencias identificadas por GitHub se conservan en `audit-repositories.json`. Los dos motores se fijaron a commits porque la publicación de escritorio de OpenJarvis tiene un ciclo independiente y Microsoft JARVIS carece de release estable en su repositorio.

| Repositorio | Versión o revisión | Licencia | Compatibilidad y decisión |
| --- | --- | --- | --- |
| [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) | `556ddf32456bdf5c40195714a3385b339b5f98f9`; release de escritorio 1.0.5 | Apache-2.0 | Núcleo. Python 3.11+, FastAPI y Uvicorn con el extra server. Probado con Python 3.12.16. |
| [Microsoft JARVIS](https://github.com/microsoft/JARVIS) | `7624cf388b47334ff8a0868e7d862dde18cfda86` | MIT | HuggingGPT original orientado a Python 3.8, servicios de inferencia antiguos y CUDA en perfil completo. El port conserva plantillas y etapas y usa HTTP, FastAPI, Pillow y NumPy. |
| [LiveKit Agents](https://github.com/livekit/agents) | 1.9.0 | Apache-2.0 | RTC, voz y eventos de interrupción con agentes. Requiere servidor LiveKit y plugins. Candidato preferente para una sola capa WebRTC. |
| [Pipecat](https://github.com/pipecat-ai/pipecat) | 1.17.0 | BSD-2-Clause | Alternativa a LiveKit Agents, con pipeline de voz y extras de transporte. Diferido para evitar dos frameworks de voz. |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | 1.2.1 como release upstream | MIT | CTranslate2 y PyAV. Adaptador local CPU opcional. El perfil Groq evita pesos en el servidor. |
| [Kokoro](https://github.com/hexgrad/kokoro) | Modelo Kokoro-82M y familia 0.9 | Apache-2.0 | Alternativa de síntesis, con PyTorch y dependencias de fonemas. El perfil local utiliza Piper y el estándar usa síntesis del navegador. |
| [openWakeWord](https://github.com/dscripka/openWakeWord) | 0.6.0 | Apache-2.0 para código | ONNX Runtime o TFLite. Los modelos distribuidos tienen licencia propia y se entrenaron para inglés. La frase española usa reconocimiento del navegador como primera implementación. |
| [browser-use](https://github.com/browser-use/browser-use) | 1.0.8 | MIT | Requiere navegador de automatización y LLM. Diferido. La investigación usa APIs de lectura y enlaces que el usuario puede abrir. |
| [Open Interpreter](https://github.com/openinterpreter/openinterpreter) | Rust 0.0.64; etiqueta Python 0.4.2 | Apache-2.0 | Diferido. La ejecución de Python está separada en un contenedor iniciado manualmente. |
| [FFmpeg](https://ffmpeg.org/download.html) | Rama upstream comprobada en GitHub | LGPL-2.1+ en la configuración base, con variantes GPL | PyAV aporta el decodificador de pista de audio. La preparación de fotogramas de video mediante una CLI FFmpeg está pendiente. [Licencia de compilaciones](https://ffmpeg.org/legal.html) |
| [PyAutoGUI](https://github.com/asweigart/pyautogui) | Sin release GitHub detectado | BSD-3-Clause | Dependencias de escritorio y captura. El cliente Windows solo necesita PowerShell y acciones locales predefinidas. |
| [Home Assistant Core](https://github.com/home-assistant/core) | 2026.11.3 | Apache-2.0 | Útil para domótica si ya existe una instancia. El encargo no identifica dispositivos o un servidor doméstico, por lo que se mantiene fuera de la instalación. |

Los repositorios originales se auditaron sin modificar sus archivos. El repositorio de JARVIS distribuye adaptadores, configuración, fuentes propias y las plantillas MIT usadas por el port. Los weights de los modelos se instalan por separado.
