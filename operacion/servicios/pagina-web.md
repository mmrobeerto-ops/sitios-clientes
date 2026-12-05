# Página web

**Qué incluye:** página para celular que abre al instante, botón de WhatsApp y llamada, formulario de cotización,
ficha de Google conectada, HTTPS, bilingüe si lo necesita. Se publica en nuestro servidor con TZANIX.

## Dos tipos (elige antes de cotizar)
| | **Estática** (ej. DiDi, Tetl) | **Con motor** (ej. BIG'S) |
|---|---|---|
| Qué es | HTML hecho a la medida en el repo del cliente | El motor de `app/`: cotizador, reservas, fotos de trabajos y panel admin |
| Para quién | Presencia, landing, campaña, negocios sin agenda | Negocios de servicios que reciben cotizaciones y citas |
| Panel para el cliente | No (los cambios los hacemos nosotros) | Sí: `https://dominio/admin` |
| Instalador | `instalar-estatico.sh` | `instalar-sitio.sh` |

## Qué pedirle al cliente
Mándale [`CUESTIONARIO_CLIENTE.md`](../../CUESTIONARIO_CLIENTE.md). Lo mínimo para arrancar: logo, teléfono/WhatsApp,
servicios con precios o rangos, zona de servicio, 6–10 fotos buenas, link de su ficha de Google y el dominio
(si no tiene, se compra a su nombre).

## Paso a paso
1. **Repo del cliente.** Crea `mmrobeerto-ops/<slug>` (privado). Ahí va su contenido: textos, fotos, logo.
   - Fotos: quita EXIF/GPS y difumina números de casa y placas antes de subirlas.
2. **Construye** la página (con Claude). Textos en inglés con su español en `content_es.json` (o al revés, según el cliente).
3. **Revísala** en celular y computadora, en los dos idiomas.
4. **Dominio.** En el registrador, registros A de `@` y `www` → `167.99.160.90`.
5. **Publica** en el servidor (como root):
   ```bash
   git -C /root/sitios-clientes pull
   # Estática:
   bash /root/sitios-clientes/deploy/servidor/instalar-estatico.sh SLUG DOMINIO https://github.com/mmrobeerto-ops/REPO.git CARPETA
   # Con motor (usa el siguiente puerto libre de CLIENTES.md):
   cd /root/sitios-clientes && sudo ADMIN_USER=USUARIO bash deploy/servidor/instalar-sitio.sh SLUG DOMINIO CORREO PUERTO
   bash /root/sitios-clientes/deploy/servidor/activar-reto.sh
   ```
   Con motor: **guarda en Bitwarden la contraseña del panel que imprime al final** (no se vuelve a mostrar).
   Luego carga su contenido con el `cargar.sh` de su repo.
6. **Diagnóstico:** `bash /root/sitios-clientes/deploy/servidor/diagnostico.sh SLUG` → todo en ✓.
7. Agrega su fila a [`CLIENTES.md`](../../CLIENTES.md).

## Antes de entregar
- [ ] Abre en celular en menos de 2 segundos y el diagnóstico sale en ✓ (HTTPS, DNS, copia de seguridad).
- [ ] WhatsApp, llamada y formulario funcionan (haz una prueba real y bórrala del panel).
- [ ] Textos sin errores, en los dos idiomas.
- [ ] Ficha de Google con el link a la página.
- [ ] Con motor: le enseñaste el panel al cliente y tiene su acceso.
- [ ] Bitácora del cliente al día. Cobra el 50 % restante.

## Cada mes
Va dentro de [Alojamiento](alojamiento.md) y [Administración](administracion.md).
