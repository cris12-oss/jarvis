# Arquitectura, despliegue y mantenimiento

## Servicios

| Componente | Función |
| --- | --- |
| FastAPI y Uvicorn | Sirven la PWA, autentican las solicitudes y coordinan memoria, tareas, documentos, voz e imágenes. |
| OpenJarvis | Recibe peticiones compatibles con Chat Completions y emite SSE. El gateway transmite los fragmentos al navegador vía WebSocket. |
| Capa HuggingGPT | Servicio aislado con plantillas MIT de Microsoft JARVIS. Reutiliza OpenJarvis para planificación, selección y síntesis. Ejecuta especialistas de imagen permitidos ante un archivo cargado. |
| PostgreSQL o SQLite | Guardan turnos terminados y una cola duradera de tareas, en el servidor en ejecución. |
| Voz | Groq Whisper o faster-whisper local para reconocimiento. Síntesis del navegador o Piper local. El flujo de texto usa WebSocket. WebRTC y voz dúplex continua quedan pendientes. |
| Windows | Lanzador PowerShell y acciones explícitas en el equipo del usuario. |

OpenJarvis se instancia con su propia factoría `create_app` y su motor `OpenAICompatEngine`. El adaptador evita el enrutamiento de modelos del motor cloud genérico y usa la base de Groq configurada por el operador. El servidor heredado de Microsoft se reemplaza por un port restringido de su arquitectura y sus plantillas. Esto elimina endpoints de inferencia retirados, transferencias a URLs arbitrarias incluidas en prompts y dependencias de CUDA del modo completo. El procesamiento actual entrega métricas visuales. El reconocimiento semántico de objetos, la generación de imágenes y el análisis de fotogramas están pendientes.

## Instalación local sin Docker

Crea un entorno Python 3.12 para el gateway y otro para OpenJarvis. Instala `requirements.multimedia.txt` en el primero y `requirements.openjarvis.txt` en el segundo. Usa `requirements.voice.txt` en el primer entorno para probar voz con modelos locales. El modelo de inferencia debe aceptar una API compatible con OpenAI. Para pruebas locales puedes usar llama.cpp y un GGUF en `http://127.0.0.1:8091/v1`.

En cada proceso establece `JARVIS_MODEL` con el ID real del modelo. Comparte el mismo `OPENJARVIS_API_KEY` entre servicios. En el servidor principal establece también `JARVIS_TOKEN` y `MICROSOFT_JARVIS_URL=http://127.0.0.1:8004`. Para usar Groq en el núcleo define `JARVIS_PROVIDER_KEY` y para transcripción define `GROQ_API_KEY`. Para usar llama.cpp define `JARVIS_PROVIDER_URL=http://127.0.0.1:8091/v1`.

Inicia los procesos desde la raíz del proyecto en sus entornos respectivos.

```text
python -m uvicorn deploy.core:app --host 127.0.0.1 --port 8000
python -m uvicorn jarvis.multimedia:app --host 127.0.0.1 --port 8004
python -m uvicorn jarvis.app:app --host 127.0.0.1 --port 8080 --ws-max-size 16384
```

Para voz local configura `JARVIS_WHISPER_MODEL` con una carpeta de modelo CTranslate2 ya descargada y `JARVIS_PIPER_VOICE` con la ruta del archivo ONNX de una voz española. El JSON de configuración debe estar junto a la voz. Consulta la licencia de cada peso antes de distribuirlo.

## Despliegue HTTPS

Usa una máquina Linux autorizada con Docker y almacenamiento persistente. Copia el proyecto y configura `.env` en el servidor con permisos de lectura limitados al operador. Usa únicamente una clave del plan Groq Free. Ajusta `JARVIS_ORIGIN` a la dirección HTTPS exacta que abrirá el cliente. Mantén el contenedor y PostgreSQL detrás del firewall. El Compose solo publica el gateway en la dirección local `127.0.0.1:8080`.

Configura DNS de un nombre que ya controles o del servicio gratuito habilitado. Pon el Caddyfile de `deploy/Caddyfile` en un Caddy instalado en la VM y define `JARVIS_DOMAIN` en el entorno de ese servicio. El firewall permite tráfico entrante 80/443 para HTTPS y SSH solo desde direcciones autorizadas. Valida el acceso a `/health`, HTTPS, WebSocket y la autenticación desde otra red. Nunca publiques los puertos de OpenJarvis, HuggingGPT o PostgreSQL.

## Operación

```bash
docker compose ps
docker compose logs --tail=150 gateway openjarvis multimedia db
docker compose exec -T db pg_dump -U jarvis -Fc jarvis > jarvis-postgres.dump
docker compose up --build -d
```

Conserva el respaldo cifrado y comprueba periódicamente una restauración en una instancia de ensayo. El respaldo contiene conversaciones y tareas. Para actualizar, fija nuevas dependencias y revisa licencias, ejecuta `python -m pytest -q` y la prueba de integración antes de reemplazar el servicio. Conserva el último commit funcional junto con el respaldo de PostgreSQL.

Compose reinicia los procesos que salen, salvo paradas explícitas. El gateway retoma tareas en cola al iniciar y registra las tareas interrumpidas como fallidas para evitar duplicarlas. `/health` indica si el servidor y su trabajador están activos. `/api/status` requiere el token y consulta la conectividad de los motores. Los estados de configuración de voz no prueban una inferencia. El chequeo Docker requiere supervisión para procesos que estén vivos pero bloqueados. La consola y los registros ofrecen esa señal sin tráfico artificial de mantenimiento.

## Modelo de seguridad

Esta instalación es de un solo usuario. Mantén secretos distintos entre navegador, motor y base de datos. Verifica origen HTTP/WebSocket, usa TLS fuera de la máquina, limita la exposición a IPs y usuarios autorizados y rota los secretos si se comprometen. La PWA usa texto escapado para resultados. Los archivos se entregan a servicios con tamaño y tipo limitados. El gateway no conserva archivos multimedia en disco. Las conversaciones y tareas sí se escriben en la base de datos. En el perfil Groq, los datos enviados al proveedor se rigen por sus condiciones.

Los conectores de investigación consultan fuentes públicas predefinidas. Los resultados generativos pueden contener errores. El agente trabaja con una cola de tareas de alcance concreto. El cliente de Windows ejecuta un menú local, sin comandos enviados por el modelo. `scripts/run-python.ps1` ejecuta manualmente un archivo en un contenedor aislado, con red desactivada, usuario sin privilegios, sin montajes y con límites. Requiere descargar previamente `python:3.12-slim` y un Docker local autorizado. Para código de alto riesgo usa aislamiento adicional mediante una VM desechable con Docker rootless.
