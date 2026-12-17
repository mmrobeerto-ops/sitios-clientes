# Costos del estudio: qué pagamos, dónde y cómo se consigue

Los **montos** (cuánto cuesta cada cosa y cuánto te queda de cada servicio) están en la **Oficina → Costos**, y las fechas de pago (cuándo vence cada cosa, con aviso 7 días antes) en la **Oficina → Pagos**,
no aquí: este repositorio es público. Aquí va el "dónde se paga y cómo se consigue".

## 1. Lo que pagas aunque no tengas clientes (fijos)

| Qué | Dónde se paga | Notas |
|---|---|---|
| Servidor `sitios-sfo` | DigitalOcean → Billing | Ahí viven todas las páginas, la Oficina, los agentes y TZANIX. Un solo servidor para todos. |
| Respaldo del servidor fuera de la máquina | DigitalOcean → Droplet → Backups | El servidor ya guarda una copia diaria (14 días) **dentro** de sí mismo. Si se pierde la máquina, se pierde también esa copia. El respaldo de DigitalOcean cuesta un porcentaje del droplet y lo cubre. |
| Dominio del estudio (tetldigital.com) | Su registrador | Anota en la Oficina cuándo vence. |
| Dominio anterior (aureasystems.mx) | Su registrador | Hay que renovarlo: redirige a tetldigital.com y ahí vive oficina.aureasystems.mx. |
| Claude (plan para trabajar) | claude.ai → Configuración → Facturación | Es la herramienta con la que se hacen las páginas y los agentes. |

**Gratis:** GitHub (repos), Let's Encrypt (HTTPS), Bitwarden (contraseñas), Meta Business Suite, Google Business
Profile, Search Console, el contador de visitas propio (`visitas.py`) y **TZANIX**.

> **¿TZANIX cuesta?** No. Es nuestro: corre en nuestro servidor y no se paga licencia. Lo que cuesta es el servidor
> donde corre (que ya pagas) y tu tiempo. Si un cliente quiere TZANIX en **su propio** servidor, ese servidor lo paga
> él y se le cobra "Protección TZANIX para otro servidor".

## 2. Lo que se suma con cada cliente

| Qué | Quién lo paga | Cómo se consigue |
|---|---|---|
| **Dominio** (.com, .com.mx, .mx) | El cliente, por año (a su nombre de preferencia) | Cloudflare Registrar o el registrador que ya use (GoDaddy en Big's y DiDi). Si lo pagas tú, cóbraselo completo más gestión. |
| Espacio en el servidor | Ya va en el servidor | Una página estática casi no pesa. Una con motor o un agente usan memoria: revisa con `diagnostico.sh`. |
| Correo profesional (opcional) | El cliente | Google Workspace o Zoho Mail, a nombre del cliente. |
| Anuncios (Meta / Google) | **El cliente, directo** con su tarjeta | Nunca con tu tarjeta: si no paga, la deuda es tuya. |

## 3. Lo que sube con el uso (agentes de IA)

Un agente gasta en dos lugares:

1. **La IA (Claude)** — se paga por "tokens" (pedacitos de texto que lee y escribe) en
   **platform.claude.com** → Billing, con saldo prepagado. Haz un **espacio de trabajo (workspace) por cliente**,
   con su propia llave y su **límite de gasto al mes**: así un agente nunca se come tu margen y sabes cuánto gasta cada uno.
   - **Haiku**: el más barato, para agentes de preguntas y respuestas (horarios, precios, ubicación).
   - **Sonnet**: el de Zoe. Para agentes con herramientas (registrar, agendar, cotizar, consultar datos).
   - **Opus**: el más capaz y el más caro; solo para casos difíciles (análisis, documentos largos).
   - "Un agente con más palabras" = un guion (prompt) más largo o más historial de plática: cuesta más por
     mensaje. Se baja con **caché de prompt** (lo fijo del guion se cobra a una fracción después de la primera vez)
     y limitando el historial (`HISTORIAL_MAX`).
2. **WhatsApp (Meta)** — se paga en Meta Business → WhatsApp Manager → método de pago, **a nombre del cliente**.
   - Si el cliente escribe primero, contestar dentro de 24 h **no cuesta**.
   - Las **plantillas** (mensajes que manda el agente sin que le escriban: recordatorios, avisos, promociones) se
     cobran por mensaje, según el país: "utilidad" (recordatorio, aviso) es barata; "marketing" (promoción) cuesta
     más. La tabla oficial: developers.facebook.com/docs/whatsapp/pricing.

**Regla:** el consumo del agente va **dentro de una mensualidad** (Pro o Sistema completo) con un límite de
conversaciones; arriba del límite se cobra aparte. Un agente vendido solo como proyecto, sin mensualidad, te
deja pagando su IA cada mes. Usa la **calculadora** de la Oficina → Costos antes de cotizar.

## 4. Agentes que se pueden vender

| Agente | Qué hace | Modelo | Ejemplo |
|---|---|---|---|
| **Recepcionista** (básico) | Contesta preguntas frecuentes, horarios, precios, ubicación; pasa a una persona | Haiku | Cualquier negocio |
| **Agenda citas** | Ve horarios libres, aparta y manda recordatorio | Sonnet | Lawn care, clínicas, talleres |
| **Cotizador** | Pregunta medidas o servicio, da precio con las reglas del negocio y guarda el prospecto | Sonnet | Big's (su cotizador en la página) |
| **Registro y seguimiento** | Registra prospectos, les da seguimiento hasta que se dan de alta | Sonnet | Zoe (DiDi) |
| **Postventa y reseñas** | Pregunta cómo les fue y pide reseña en Google | Haiku | Cualquiera con servicio terminado |
| **Reactivación** | Escribe (con plantilla) a clientes que no han vuelto, con una promoción | Haiku + plantilla de marketing | Negocios con clientela repetida |
| **Interno del dueño** | Le contesta al dueño: "¿cuántas citas hubo?", "¿quién no ha pagado?" | Sonnet | Con tablero de seguimiento |

Canal: WhatsApp (lo más común), el chat de la página, Messenger o Instagram.

## 5. Si llega un proyecto más grande

Señales de que el servidor ya no alcanza: `diagnostico.sh` muestra memoria arriba de 80 % seguido, las páginas
tardan más de 3 segundos en "Revisar páginas", o el servidor se reinicia solo.

| Opción | Cuándo | Dónde |
|---|---|---|
| **Agrandar el droplet** (4 GB, 8 GB) | Muchas páginas con motor o varios agentes con tráfico | DigitalOcean → Droplet → Resize (se apaga unos minutos; hazlo de noche) |
| **Servidor aparte para ese cliente** | Un cliente grande (tienda, muchos usuarios) o que pide estar separado | Nuevo droplet + `instalar-sitio.sh`; su costo va en su mensualidad |
| **Base de datos administrada** | Solo si un proyecto tiene muchos usuarios escribiendo a la vez | DigitalOcean → Databases. SQLite alcanza para todo lo demás |
| **Almacenamiento de archivos** | Muchas fotos o videos | DigitalOcean Spaces |

Antes de aceptar un proyecto así, pide a Claude el estimado con los datos del proyecto y súmalo en la cotización:
**el cliente paga su infraestructura**, tú cobras por montarla y operarla.
