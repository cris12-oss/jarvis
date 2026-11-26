# JARVIS

Asistente personal de un solo usuario. OpenJarvis es el motor conversacional. Un servicio basado en las cuatro etapas de HuggingGPT de Microsoft JARVIS procesa imágenes con expertos locales de métricas visuales. La interfaz en español admite navegador, Android mediante PWA y un lanzador ligero para Windows.

## Estado

La versión del paquete tiene pruebas ejecutadas contra servicios locales y una receta de despliegue remoto. Consulta el informe de pruebas para conocer qué casos están verificados y cuáles necesitan infraestructura o validación adicional.

## Inicio con Docker

1. Copia `.env.example` a `.env`.
2. Genera tres secretos distintos de 32 bytes en hexadecimal para `JARVIS_TOKEN`, `OPENJARVIS_API_KEY` y `POSTGRES_PASSWORD`. En Linux puedes ejecutar `openssl rand -hex 32` para cada valor.
3. Configura `GROQ_API_KEY` de una cuenta Free. Deja `JARVIS_ORIGIN=http://127.0.0.1:8080` para el primer arranque local.
4. Ejecuta `docker compose up --build -d`, luego `docker compose ps`.
5. Abre `http://127.0.0.1:8080` e introduce `JARVIS_TOKEN`.

Se requieren Python 3.12 para uso sin contenedores o Docker Engine con Compose para el despliegue. El perfil Compose usa PostgreSQL. El perfil de desarrollo usa SQLite salvo que configures `DATABASE_URL`. En el perfil remoto los nombres y versiones de modelos dependen del proveedor Free.

## Perfil local sin Groq

Con Docker activo, guarda el modelo GGUF en `models/model.gguf`, define `JARVIS_MODEL=qwen-local` en `.env` y arranca con `docker compose -f compose.yaml -f compose.offline.yaml up --build -d`. La configuración de voz local se documenta en la guía técnica.

## Documentación

- [Manual de usuario](docs/manual.md)
- [Arquitectura, despliegue y mantenimiento](docs/tecnica.md)
- [Despliegue en Render Free](docs/render.md)
- [Auditoría de repositorios](docs/auditoria.md)
- [Costos y límites](docs/costos.md)
- [Informe de pruebas](docs/pruebas.md)

El código de terceros conserva sus licencias. El núcleo OpenJarvis se instala desde el SHA fijado en el archivo de dependencias. Las plantillas de Microsoft JARVIS conservan el aviso MIT junto a su archivo YAML.
