# Manual de usuario

## Acceso

En el navegador, abre la dirección HTTPS de la instalación y pega el token de la instancia. El token queda en la memoria de la página y se limpia al cerrar sesión. En Android usa un navegador compatible y su opción **Instalar aplicación** o **Añadir a pantalla de inicio**. El modo PWA necesita acceso al servidor.

En Windows puedes abrir el mismo sitio o ejecutar el lanzador desde una terminal PowerShell.

```powershell
.\scripts\JARVIS-Windows.ps1 -Url 'https://jarvis.ejemplo.test/'
```

El menú abre la interfaz, Bloc de notas, Calculadora o Documentos mediante una selección local. Funciona con permisos del usuario actual. El nombre del servidor debe pertenecer a tu instalación.

## Conversación y voz

Escribe un mensaje y selecciona **Enviar**. La interfaz muestra fragmentos mientras llegan e indica el tiempo hasta el primer texto y la duración total. **Interrumpir** detiene la respuesta actual y el audio en reproducción. La grabación también cancela la respuesta en curso. El historial conserva los turnos completados y puede borrarse desde la interfaz.

**Grabar** solicita permiso de micrófono. Selecciona **Enviar voz** al terminar la grabación. La grabación tiene un máximo de 30 segundos y requiere un transcriptor configurado. **Leer respuestas** usa síntesis del navegador o Piper si se configuró en el servidor. El navegador y el sistema pueden ofrecer distintas voces.

**Hola, Jarvis** inicia la escucha opcional en navegadores que ofrezcan SpeechRecognition. Di la frase y el mensaje. Si dices solamente la frase se abre la grabación. La escucha es de primer plano y el navegador puede enviar audio a su proveedor de reconocimiento. La detección de interrupción por actividad de voz y la escucha con el teléfono bloqueado están pendientes.

## Tareas y archivos

- **Investigar** recupera hasta cinco registros bibliográficos de Crossref y solicita una síntesis. Consulta los DOI recuperados y contrasta los resúmenes.
- **Buscar en Wikipedia** consulta la edición en español y cita enlaces a las páginas encontradas.
- **Enviar a segundo plano** coloca una consulta conversacional en cola. Puedes cerrar el navegador y volver a revisar su estado.
- **Analizar imagen** acepta PNG, JPEG y WebP de hasta 6 MiB. Puedes escribir una instrucción en el cuadro de conversación antes de adjuntar el archivo. El servicio actual mide tamaño, formato, color, brillo y contraste.
- **Transcribir audio o video** extrae texto de la pista sonora mediante el transcriptor configurado. Usa archivos de hasta 8 MiB y un formato admitido.
- **Exportar respuesta a Word** descarga la última respuesta completada de la conversación.

El panel **Servicios** muestra la conectividad de OpenJarvis y del procesador de imágenes y la configuración de voz.
