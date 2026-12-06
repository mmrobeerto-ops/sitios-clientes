# Operación de Tetl Digital

Cómo funciona el negocio, dónde vive cada cosa y qué hacer en cada caso.
Este repositorio es **público**: aquí solo va el "cómo se hace". Los datos de clientes, lo que se les cobra
y las contraseñas **nunca** se guardan aquí (ver "Dónde vive cada cosa").

| Archivo | Para qué |
|---|---|
| [README.md](README.md) | Modelo de negocio, organización y rutina (este archivo) |
| [servicios/](servicios/) | Paso a paso de cada servicio que vendemos, de la venta a la entrega |
| [costos.md](costos.md) | Qué nos cuesta dar cada servicio, dónde se paga y qué agentes se pueden vender (montos en la Oficina → Costos) |
| [FALLAS.md](FALLAS.md) | Qué hacer si una página se cae o algo falla, con los comandos |
| [plantilla-cliente/](plantilla-cliente/) | Carpeta modelo para cada cliente nuevo (ficha, bitácora, cobros, accesos) |

**La Oficina** (tu panel privado, en tu servidor): clientes, servicios con su checklist, bitácora, cobros, tarifas,
estas guías y "Revisar páginas". Los datos viven **solo en el servidor**, nunca en GitHub.
Se instala una vez con `deploy/servidor/instalar-oficina.sh` (ver la sección 5).

---

## 1. El modelo de negocio

Tetl es un **estudio digital para negocios de servicios** (jardinería, limpieza, talleres, clínicas, flotillas…)
en Tijuana y con clientes hispanos en Estados Unidos. No vendemos "una página": vendemos **un sistema que trae
clientes, los atiende y mide los resultados**, montado en servidores propios.

El dinero entra de dos formas:

1. **Proyecto (pago único).** Lo dejamos funcionando: página web, agente de IA, tablero de seguimiento, optimizador.
   Se cobra 50 % de anticipo y 50 % al entregar.
2. **Mensualidad (recurrente).** Nos quedamos con el cliente: alojamiento con TZANIX, cambios, publicidad,
   visibilidad en IA, agente de IA funcionando y el reporte mensual. Mínimo 3 meses.

**Lo que hace crecer el negocio es la mensualidad**, no el proyecto. Un proyecto se cobra una vez; diez clientes
pagando mensualidad son un sueldo fijo. Por eso la meta con cada cliente es que se quede en un paquete mensual.

Las tres etapas del sistema (las mismas de la página):

| Etapa | Servicios | Cobro |
|---|---|---|
| **Atraer** | Página web · Manejo de publicidad · Visibilidad en IA | Proyecto + mensualidad |
| **Atender** | Agente de IA · Seguimiento de clientes · Optimizador | Proyecto + mensualidad |
| **Medir** | Reporte de resultados | Incluido en los paquetes mensuales |
| **Base** | Alojamiento con TZANIX · Administración y cambios | Mensualidad |

**Costos que pagamos nosotros** (hay que cubrirlos con lo que se cobra):
- Servidor `sitios-sfo` en DigitalOcean: un solo servidor carga todas las páginas, el costo por cliente es bajo.
- Dominios (GoDaddy u otro): se le cobran al cliente por año con un cargo de gestión.
- IA (API del modelo) y API de WhatsApp: se cobran dentro de la mensualidad del agente o aparte, según el uso.
- Lo que el cliente invierte en anuncios lo paga **directo** a Meta o Google, nunca pasa por nosotros.

---

## 2. Dónde vive cada cosa

| Qué | Dónde | Quién lo ve |
|---|---|---|
| Motor de páginas, instaladores, esta guía | Este repo (`sitios-clientes`) | Público |
| Contenido de cada cliente (textos, fotos, logo) | Un repo por cliente (`bigs-lawn-`, `didialiado`…) | Según el repo |
| Lista técnica de clientes (dominio, servidor, puerto) | [`CLIENTES.md`](../CLIENTES.md) | Público, sin datos sensibles |
| **Ficha de cada cliente, bitácora de trabajos, cobros, tarifas** | **La Oficina** (panel privado en el servidor) | Solo tú |
| **Contraseñas, llaves, accesos** | **Gestor de contraseñas** (Bitwarden, gratis) | Solo tú |
| Página en vivo y sus datos | Servidor `sitios-sfo` (167.99.160.90): `/opt/sitios/<slug>` y `/var/lib/sitios/<slug>` | Servidor |
| Copias de seguridad diarias | Servidor: `/var/backups/sitios/<slug>` (14 días) | Servidor |

### Contraseñas: una sola regla
**Todas** van en Bitwarden (o 1Password), en una carpeta por cliente con el mismo nombre que su slug.
Nunca en GitHub, en notas del celular ni en WhatsApp. En los documentos solo se escribe *dónde* está:
"Bitwarden → bigs → Panel admin".

Por cliente se guarda normalmente:
- Panel de su página (`https://dominio/admin`): usuario y contraseña (el instalador la muestra una sola vez).
- Dominio (GoDaddy u otro): de quién es la cuenta. Lo ideal es que la cuenta sea **del cliente** y nos dé acceso.
- Meta Business / Google Ads / Ficha de Google: acceso como **socio o administrador**, no su contraseña personal.
- WhatsApp Business API y agente de IA: llaves y número.
- Correo del negocio si lo administramos.

### Nombres (siempre iguales en todos lados)
Cada cliente tiene un **slug** corto, en minúsculas y sin espacios: `bigs`, `didialiado`, `tetl`.
Se usa igual en el servidor (`sitio-bigs`), en Bitwarden, en su carpeta privada y en `CLIENTES.md`.

---

## 3. Un cliente, de principio a fin

1. **Primer contacto.** Revisión gratis de 10 minutos de su página o su ficha de Google. Anota qué necesita.
2. **Cotización cerrada.** Elige servicios con la tarifa privada, manda la cotización y pide el 50 %.
3. **Alta.** En la Oficina: **+ Cliente nuevo**, llena su ficha y agrega sus servicios (cada uno crea su
   checklist con los pasos de su guía). Crea su carpeta en Bitwarden con el mismo slug. Mándale el [`CUESTIONARIO_CLIENTE.md`](../CUESTIONARIO_CLIENTE.md).
4. **Construcción.** Ve palomeando su checklist en la Oficina. Anota en su bitácora lo que se hace.
5. **Entrega.** Checklist completo, agrega su fila a `CLIENTES.md`, cobra el otro 50 % (Cobros → Marcar pagado).
6. **Mensualidad.** Cada mes: **Generar cobro del mes** en su ficha, reporte, cambios pedidos. Todo en su bitácora.

---

## 4. Rutina

**Cada día (2 minutos):** que las páginas abran. Si algo raro: `bash /root/sitios-clientes/deploy/servidor/diagnostico.sh`.

**Cada semana (15 minutos), en el servidor:**
```bash
bash /root/sitios-clientes/deploy/servidor/diagnostico.sh
```
Si dice `TODO BIEN ✓`, listo. Si no, ve a [FALLAS.md](FALLAS.md).

**Cada mes, por cliente:**
- Reporte de resultados (visitas con `visitas.py`, mensajes, anuncios).
- Anotar en su bitácora lo que se hizo y cobrar la mensualidad.
- Actualizar el servidor una vez al mes: `apt update && apt upgrade -y` (de noche, y después correr el diagnóstico).

**Cada año:** renovar dominios (GoDaddy avisa) y revisar tarifas.

---

## 5. Instalar la Oficina (una sola vez)

1. El DNS de `aureasystems.mx` está en **Cloudflare** (GoDaddy solo apunta a `val`/`watson.ns.cloudflare.com`).
   En Cloudflare → `aureasystems.mx` → DNS → **Agregar registro**: tipo **A**, nombre `oficina`,
   IPv4 `167.99.160.90`, proxy **apagado** (nube gris, "Solo DNS"). Revisa en el servidor que ya responda:
   `getent ahostsv4 oficina.aureasystems.mx` debe dar `167.99.160.90`.
2. En el servidor, como root:
   ```bash
   git -C /root/sitios-clientes pull
   OFICINA_USER=tu-usuario bash /root/sitios-clientes/deploy/servidor/instalar-oficina.sh oficina.aureasystems.mx tu@correo.com
   ```
3. Al final imprime la contraseña **una sola vez**: guárdala en Bitwarden.
4. Entra a `https://oficina.aureasystems.mx` → **Respaldo → Importar** y pega el archivo inicial que te preparó Claude.

Para actualizarla después de un cambio: `git -C /root/sitios-clientes pull` y vuelve a correr el mismo comando
(no toca tus datos ni tu contraseña). Copia diaria en `/var/backups/oficina` (30 días); de vez en cuando,
**Respaldo → Descargar** para tener una copia fuera del servidor.

