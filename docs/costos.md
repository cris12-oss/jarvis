# Costos y disponibilidad

Fecha de consulta: 26 de noviembre de 2026. **Gasto contratado durante el trabajo: S/0.** El equipo remoto, las cuentas y las cuotas deben comprobarse en su consola antes del alta.

| Proveedor | Evaluación |
| --- | --- |
| Oracle Cloud Always Free | Candidato principal para Docker y PostgreSQL persistente. A1 incluye 1.500 horas OCPU y 9.000 GB-hora al mes, equivalentes a 2 OCPU y 12 GB en condiciones Always Free. Hay restricciones de capacidad y recuperación por inactividad. [Límites oficiales](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) |
| Groq Free | Candidato para conversación y transcripción. El límite publicado de GPT-OSS 20B es 30 RPM, 1.000 RPD y 8.000 TPM. Whisper Large V3 Turbo muestra 20 RPM y 2.000 RPD con cuotas de audio. Los límites reales dependen de la cuenta y el modelo. [Cuotas](https://console.groq.com/docs/rate-limits) |
| Hugging Face | Útil para descargar modelos licenciados. La página de alta indica que los Spaces Docker y Gradio requieren plan de pago, mientras la documentación general describe hardware gratuito con suspensión. La consola de la cuenta debe confirmar elegibilidad. [Alta de Spaces](https://huggingface.co/spaces/launch) · [Suspensión](https://huggingface.co/docs/hub/spaces-gpus) |
| Supabase Free | PostgreSQL administrado, 500 MB y pausa tras una semana de inactividad. Alternativa al contenedor PostgreSQL, con disponibilidad condicionada. [Plan Free](https://supabase.com/pricing) |
| Cloudflare Workers Free | Posible distribución de frontend o proxy con límites de 100.000 solicitudes al día, 10 ms de CPU y 128 MB por Worker. El backend Docker necesita otro host. [Límites de Workers](https://developers.cloudflare.com/workers/platform/limits/) |
| Vercel Hobby | Alternativa para frontend de uso personal y no comercial, con cuotas de funciones. El proceso Python permanente y PostgreSQL necesitan infraestructura separada. [Hobby](https://vercel.com/docs/plans/hobby) |

La disponibilidad permanente bajo S/0 depende de acceso a una VM, capacidad del proveedor, cuotas, DNS, TLS, continuidad de la cuenta y recuperación tras incidentes. Ninguna prueba del paquete acredita 24/7. La receta propuesta mantiene el gasto de servicios en S/0 solo mientras se utilicen recursos existentes o planes gratuitos en sus límites. La ejecución local de pruebas consume almacenamiento, electricidad y conectividad del equipo.
