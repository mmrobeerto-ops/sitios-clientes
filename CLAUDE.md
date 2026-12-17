# sitios-clientes

Motor de páginas web para negocios de servicios (lawn care, limpieza, etc.) e instaladores del servidor. El contenido de cada cliente vive en SU PROPIO repo (ej. `bigs-lawn-`).

- `app/` — el motor (FastAPI + SQLite + HTML/JS sin framework). Igual para todos los clientes.
- `deploy/servidor/` — instaladores para Ubuntu: `instalar-sitio.sh` (motor), `instalar-estatico.sh` (HTML de otro repo), `nginx-seguridad.conf`.
- `CLIENTES.md` — lista de clientes, dominios, servidores y puertos.
- `oficina/` — panel privado del estudio (clientes, servicios con checklist, bitácora, cobros, pagos del estudio, tarifas, guías). El código es público; los datos viven solo en el servidor (`/var/lib/oficina`). Se instala con `deploy/servidor/instalar-oficina.sh`.
- `operacion/` — cómo opera el estudio: servicios paso a paso, `FALLAS.md` (guía de fallas) y plantilla de carpeta de cliente. Si el usuario reporta una falla del servidor, pide primero la salida de `bash /root/sitios-clientes/deploy/servidor/diagnostico.sh`.
- `tetl/` — sitio propio del estudio (Tetl Digital, tetldigital.com; aureasystems.mx redirige ahí): `tetl/sitio/` se publica tal cual; `tetl/_construir/` lo genera (`bash tetl/_construir/construir.sh`). No editar el HTML de `tetl/sitio/` a mano: se sobrescribe.

Reglas:
- Pruebas: `python -m pytest -q` (deben pasar antes de cada commit).
- Fotos de clientes: quitar EXIF/GPS y difuminar números de casa y placas antes de subirlas.
- Nunca guardar contraseñas, tokens ni llaves en el repositorio. Este repo es PÚBLICO: tampoco datos de clientes, cobros ni tarifas.
- El usuario habla español; textos de las páginas en inglés con traducción en `app/static/i18n/es.json` y en el `content_es.json` del repo de cada cliente.
