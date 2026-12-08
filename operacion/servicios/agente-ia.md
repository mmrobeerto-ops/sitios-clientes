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

## Páginas de jardinería (motor `sitios-clientes`): ya viene incluido
El motor trae su propio asistente de WhatsApp (`app/agente_wa.py`): contesta en inglés y español con los datos
del panel (servicios, precios, zonas, días libres), aparta reservas **pendientes**, guarda cotizaciones y pasa la
plática al dueño. Las pláticas se ven en `/admin` → 💬 WhatsApp (encender/apagar, reglas extra, "yo atiendo").
1. Actualiza la página: `git pull` y `instalar-sitio.sh` (instala la librería de Claude).
2. Conecta el número con 360dialog (Coexistence) o Meta, y saca la clave de Claude.
3. `sudo bash deploy/servidor/configurar-whatsapp.sh SLUG DOMINIO` → pide las claves (WhatsApp, Claude y el Gmail para los avisos al dueño) y registra el webhook.
   Cada cita, cotización o plática que necesita al dueño le llega por correo (y por WhatsApp a otro número, si tiene).
4. Las reglas propias del cliente van en el repo del cliente (`agent_instructions` en su script de carga) o en el panel.

## Paso a paso (otros negocios)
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
