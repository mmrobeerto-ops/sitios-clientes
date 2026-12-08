# Agente de IA (WhatsApp)

**Qué incluye:** un asistente que contesta por WhatsApp día y noche con los precios, horarios y reglas del negocio,
aparta citas, registra prospectos y **pasa la plática a una persona** cuando hace falta. Ejemplo hecho: Zoe, de
Aliado Zona Este (DiDi).

## Costos que hay que cubrir (dilos en la cotización)
- **API de WhatsApp (Meta):** cobra por conversación. Va a nombre del cliente o lo incluimos en su mensualidad.
- **API del modelo de IA:** cobra por uso. Se incluye en la mensualidad del agente con un límite razonable.
- Qué agentes se pueden vender, qué modelo usa cada uno y cuánto cuesta su consumo: [costos.md](../costos.md)
  y la calculadora de la Oficina → Costos.

## Qué pedirle al cliente
- Un número de teléfono **que no esté usando en WhatsApp normal** (o pasar el suyo a WhatsApp Business API).
- Su Meta Business verificado (o lo creamos a su nombre).
- Toda la información que el agente debe saber: servicios, precios, zonas, horarios, preguntas frecuentes,
  qué NO debe prometer, a quién pasar la plática y a qué número.

## Paso a paso
1. Escribe en su carpeta privada el **guion del agente**: qué sabe, qué tono usa, qué nunca dice, cuándo pasa a persona.
2. Configura WhatsApp Business API en Meta: número, **token permanente** (usuario del sistema, no el temporal de 24 h) y webhook.
3. Instala el agente en el servidor (pídeselo a Claude con el guion; usa como base el de DiDi). Anota en la ficha:
   dónde corre, nombre del servicio y webhook.
4. Llaves (token de WhatsApp, llave de la IA) → **Bitwarden** y al archivo `.env` del servidor. Nunca en el repo.
5. Prueba 20 conversaciones reales: preguntas normales, raras y groseras. Corrige el guion.

## Antes de entregar
- [ ] Contesta bien las 10 preguntas más comunes del negocio.
- [ ] Pasa a persona cuando se le pide o no sabe.
- [ ] No inventa precios ni promete lo que el negocio no hace.
- [ ] Los prospectos quedan registrados donde el cliente los ve.

## Cada mes
- Lee 10–20 conversaciones al azar y mejora el guion.
- Revisa el gasto de WhatsApp y de la IA contra lo que se cobra.
- Cuenta: conversaciones, citas, pasadas a persona → al [reporte](reporte.md).

---

# Agente de IA en una página con motor (chat en la página)

Las páginas con motor (`app/`) ya traen el chat. Está apagado hasta que se activa en el servidor de ese cliente.
Qué hace: contesta en inglés o español (según escriba el cliente), da el precio con el estimador de la página,
busca días libres en el calendario, agenda la cita (queda **pendiente** para que el dueño la confirme) y le avisa al dueño
al celular. Si el cliente pide algo que no está en la lista, una queja o hablar con una persona, deja la solicitud y avisa.
El dueño ve las pláticas en `/api/admin/chats` (y las citas y solicitudes en su panel, con origen "AI chat").

## Activarlo (en el servidor, como root)

1. En platform.claude.com: un **espacio de trabajo por cliente**, con **límite de gasto** al mes, y una llave de ese espacio.
2. Edita `/etc/sitios/<slug>.env` (nunca en el repositorio) y agrega:

   ```
   JARDIN_AGENTE=1
   ANTHROPIC_API_KEY=<la llave del paso 1>
   JARDIN_NTFY_TOPIC=<slug>-avisos-<algo-largo-al-azar>
   ```

   Opcionales: `JARDIN_AGENTE_MODELO` (por omisión `claude-opus-5-5`), `JARDIN_AGENTE_ESFUERZO` (`low`),
   `JARDIN_AGENTE_MAX_DIA` (tope de mensajes de clientes al día, 300), `JARDIN_AVISOS_IDIOMA` (`es` o `en`).
   Aviso por correo además del celular: `JARDIN_AVISOS_EMAIL`, `JARDIN_SMTP_HOST=smtp.gmail.com`, `JARDIN_SMTP_PORT=465`,
   `JARDIN_SMTP_USER`, `JARDIN_SMTP_PASSWORD` (contraseña de aplicación de Gmail, no la normal).
3. Actualiza e instala dependencias, y reinicia: `bash /root/sitios-clientes/deploy/servidor/instalar-sitio.sh ...` como siempre
   (instala `anthropic` de `requirements.txt`) y `systemctl restart sitio-<slug>`.
4. En el celular del dueño: app **ntfy** (gratis, Android y iPhone) → suscribirse al tema que pusiste en `JARDIN_NTFY_TOPIC`.
   Los avisos llegan con cada cita o solicitud, también las que llegan por el formulario normal de la página.
5. Prueba: pide precio, agenda una cita en inglés y otra en español, pide "hablar con el dueño". Revisa que llegue el aviso,
   y borra o cancela las citas de prueba en el panel.

## Cuidado

- El tema de ntfy es como una contraseña: largo y al azar. Quien lo sepa puede leer los avisos.
- La política de privacidad de la página ya menciona el chat cuando está activo.
- Revisa el gasto del espacio de trabajo la primera semana y ajusta el límite. El costo por plática está en la Oficina → Costos.
