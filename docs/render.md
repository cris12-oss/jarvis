# JARVIS en Render Free

`render.yaml` define un servicio web Docker Free. El contenedor sirve la interfaz pública y mantiene OpenJarvis y HuggingGPT en direcciones internas. La memoria y las tareas viven en PostgreSQL de Supabase. Groq Free proporciona el modelo de conversación y la transcripción.

1. Vincula GitHub con Render y selecciona `cris12-oss/jarvis` como Blueprint.
2. En un proyecto Supabase Free dedicado, abre **Connect** y selecciona **Session pooler**. Introduce la URI con la contraseña real en el secreto `DATABASE_URL` de Render. Incluye `sslmode=require` en la consulta de la URI. Si la contraseña contiene caracteres reservados, codifícala como parte de la URI.
3. Crea una clave en Groq Free e introdúcela como `GROQ_API_KEY` en el formulario de secretos de Render.
4. Aplica el Blueprint con el plan **Free**. Render genera los secretos de acceso al asistente y del motor interno. El valor de `JARVIS_TOKEN` sirve para iniciar sesión en la URL HTTPS del servicio.
5. Valida `/health`, una respuesta en español, historial persistente y voz. El trabajador utiliza el mismo proceso web y sigue disponible mientras el servicio esté activo.

Para un solo dispositivo o una prueba de integración, usa una instancia sin tarjeta registrada y conserva el plan Free. Render suspende el servicio tras 15 minutos de inactividad. Supabase puede pausar proyectos gratuitos por inactividad y Groq aplica límites por modelo. Los secretos se conservan en las consolas de los proveedores.

PostgreSQL usa un esquema dedicado `jarvis_private`. Conserva las opciones por defecto de la Data API o evita añadir ese esquema a la lista de esquemas expuestos. Para reutilizar una instancia con otras aplicaciones, usa un rol dedicado con permisos solamente en su esquema.
