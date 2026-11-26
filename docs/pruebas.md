# Informe de pruebas

Evaluación del 26 de noviembre de 2026, hora de Lima. El ensayo de funcionamiento utilizó Windows, Python 3.12.16, OpenJarvis fijado a `556ddf3`, llama.cpp CPU y modelos Qwen 2.5 de 0.5B y 1.5B. El perfil de voz utilizó Piper y faster-whisper tiny con una voz española de prueba. No se usó una cuenta de pago.

| Función | Resultado y evidencia |
| --- | --- |
| Conversación y streaming | La prueba real con Qwen 1.5B respondió «Dos más dos es cuatro». El primer fragmento llegó en 2287 ms y el turno completo en 5970 ms, con nueve fragmentos. Otra conversación en navegador tardó 17.8 s en emitir el primer fragmento mientras había otras cargas. El modelo 0.5B respondió incorrectamente a la misma pregunta. Una pregunta no valida calidad general ni latencia de producción. |
| Interrupción | El gateway recibió la orden de detener y devolvió `stopped` tras el primer fragmento. La prueba automatizada verifica la cancelación del receptor y la exclusión del turno parcial del historial. El caso hablado con detección de actividad de voz queda pendiente. |
| Memoria y recuperación | Un segundo proceso Uvicorn abrió la misma base SQLite, conservó un turno de prueba y devolvió HTTP 200. Las pruebas de cola confirman el tratamiento de tareas interrumpidas. |
| Integración HuggingGPT | Se verificó el procesamiento real de un PNG de 144 × 64 y el color RGB 205, 24, 36. Una ejecución inicial devolvió 503 y las primeras síntesis ignoraron las mediciones. La revisión incorporó límites por etapa, expertos de respaldo y un resumen determinista de las métricas. La última prueba real devolvió las métricas correctas en 54.3 s. El modelo generó una interpretación que llamó azul al color medido. La interfaz muestra únicamente el resumen de mediciones. La interpretación se conserva en la respuesta del API para diagnóstico. |
| Investigación y tareas | Crossref devolvió cinco DOI y el trabajador completó una tarea real en 59.8 s con 1.5B tras limitar el contexto y la salida. La primera ejecución de ese modelo superó 70 s. Se recuperaron también dos extractos reales de Wikipedia. La síntesis y la pertinencia de los DOI requieren revisión. |
| Documentos | El gateway generó un DOCX válido de 36.644 bytes. La prueba leyó `word/document.xml` y cotejó el contenido. |
| Síntesis y reconocimiento | Piper generó 3.042 s de audio. El API de faster-whisper reconoció español en WAV y en la pista de un MP4. Reconoció «Jarvis» como «Jardis» y «Harvey’s» respectivamente. Chromium también completó un turno con audio inyectado como micrófono, WebSocket y una respuesta WAV de 15.916 bytes sin errores JavaScript. |
| Activación por voz | El navegador tiene una implementación de primer plano de la frase. El reconocimiento del navegador no activó la frase con audio de prueba inyectado. Falta validarlo con un teléfono o micrófono físico y medir falsos positivos y negativos. |
| Seguridad | Las pruebas confirmaron HTTP 401 sin token, rechazo de un origen ajeno con HTTP 403, cierre WebSocket ante token erróneo y límites de tamaño y formato. En el acceso HTTPS temporal se verificó una ruta privada con y sin token. pip-audit consultó 36 dependencias fijadas del gateway y procesador de imágenes y no encontró vulnerabilidades conocidas en ese perfil. |
| Acceso remoto | Un Cloudflare Quick Tunnel temporal devolvió HTTP 200, rechazó el historial sin token y transmitió fragmentos con WSS autenticado. Los procesos del túnel y su gateway se detuvieron al concluir. Falta un servidor permanente y una observación de disponibilidad. |
| Control de Windows y ejecución de código | Se verificaron el menú y la salida del lanzador mediante Windows PowerShell. Se ejecutó un programa Python benigno dentro del contenedor restringido y se comprobó que el contenedor carecía de ruta IPv4. Las acciones de Windows iniciadas desde un agente y la ejecución autónoma de código quedan pendientes. |
| Docker y PostgreSQL | GitHub Actions construyó las imágenes Docker y comprobó la persistencia de PostgreSQL tras reiniciar el gateway. La prueba de caída incrementó el contador de reinicios de Docker y conservó la memoria PostgreSQL. [Ejecución con prueba de recuperación](https://github.com/cris12-oss/jarvis/actions/runs/45902855662) |
| Navegador y pantalla móvil | Chromium completó el inicio de sesión y descargó JARVIS.docx. La emulación Pixel 7 no tuvo desbordamiento horizontal ni errores JavaScript. También se comprobó el manifiesto PWA y el service worker activo en ambas vistas. |
| WebRTC y Android físico | Pendientes. El navegador usa WebSocket y PWA. |

## Repetición

La validación en GitHub Actions pasó con siete pruebas Python y comprobaciones de JavaScript, Docker, PostgreSQL, reinicio automático y ejecución de Python en el contenedor. [Validación de CI](https://github.com/cris12-oss/jarvis/actions/runs/45902855662)

- `python -m pytest -q` para pruebas de contrato con dobles de motor donde corresponde y datos temporales.
- `python tests/smoke_local.py --origin http://127.0.0.1:8080` para pruebas HTTP y WebSocket conectadas a los servicios reales. Define `JARVIS_TOKEN` en el entorno.
- `python tests/smoke_voice.py` para voz con Piper y Whisper configurados. Define `JARVIS_TOKEN` y, opcionalmente, `JARVIS_ORIGIN` y `JARVIS_SAVE_WAV`.

Los archivos JSON de entrega registran resultados y salidas originales. Las pruebas locales usan archivos temporales y entradas creadas para validación. El costo registrado de contratación fue S/0.
