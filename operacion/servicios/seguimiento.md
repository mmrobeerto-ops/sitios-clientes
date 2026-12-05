# Seguimiento de clientes (CRM)

**Qué incluye:** todos los mensajes (WhatsApp, Facebook, formulario de la página) en un tablero con etapas
(Nuevo → Cotizado → Cliente / Perdido), y aviso cuando alguien lleva tiempo sin respuesta.

## Estado
🟡 **Falta construir el tablero.** Hoy existe en partes: el panel del motor guarda cotizaciones y reservas, y el
agente de DiDi registra prospectos. Para el primer cliente que lo compre, pídele a Claude que lo construya dentro del
motor (`app/`) para que quede para todos.

Mientras tanto, la opción rápida es usar una herramienta hecha (Kommo, HubSpot gratis o Google Sheets con etapas)
configurada a nombre del cliente.

## Paso a paso (cuando ya exista el tablero)
1. Define con el cliente sus etapas y quién atiende cada una.
2. Conecta las entradas: formulario de la página, agente de IA, WhatsApp.
3. Define el tiempo máximo sin respuesta para el aviso (ej. 2 horas en horario laboral).
4. Enséñale al cliente a mover a sus prospectos de etapa.

## Cada mes
- Cuántos prospectos entraron, cuántos se cerraron, tiempo de respuesta → al [reporte](reporte.md).
