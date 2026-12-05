# Reporte de resultados

**Qué incluye:** cada mes, una página privada (o PDF mientras no exista la página) con los números reales del cliente.
Es lo que más convence a un cliente de quedarse: **ve que su dinero trae resultados.**

## Estado
🟡 Se arma a mano. Falta la página automática por cliente (se construye en el motor con el primer cliente que la pague).

## Qué lleva (solo datos reales, nunca inventados)
| Dato | De dónde sale |
|---|---|
| Visitas reales a la página, origen, celular vs computadora | `python3 /root/sitios-clientes/deploy/servidor/visitas.py SLUG 30` |
| Cotizaciones y reservas | Panel `/admin` del cliente |
| Mensajes de WhatsApp y conversaciones del agente | Meta / registro del agente |
| Gasto en anuncios, alcance, mensajes, costo por mensaje | Meta Ads / Google Ads |
| Visibilidad en IA y Google | Capturas mensuales ([visibilidad-ia.md](visibilidad-ia.md)) |
| Cambios hechos en el mes | Bitácora del cliente |
| Comparación contra el mes anterior | Reporte anterior |

## Paso a paso (primeros días de cada mes)
1. Junta los datos de la tabla.
2. Pídele a Claude: "arma el reporte de SLUG de MES con estos datos" y pega los números.
3. Mándalo al cliente junto con el cobro de la mensualidad.
4. Guarda una copia en su carpeta privada (`reportes/AAAA-MM`).
