# Clientes

Una fila por página web. Sin contraseñas aquí: esas van en el gestor de contraseñas.
Cómo se opera todo (alta de clientes, servicios paso a paso, fallas): [`operacion/`](operacion/README.md).

**Ficha, bitácora y cobros de cada cliente:** en la Oficina (panel privado, `instalar-oficina.sh`), no aquí.

**¿Algo falla?** En el servidor: `bash /root/sitios-clientes/deploy/servidor/diagnostico.sh` y sigue [`operacion/FALLAS.md`](operacion/FALLAS.md).

| Cliente | Carpeta | Dominio | Servidor | Puerto | Estado |
|---|---|---|---|---|---|
| BIG'S Lawn Service LLC (Salem, OR) | repo `mmrobeerto-ops/bigs-lawn-` | bigslawn.com (GoDaddy) | DigitalOcean SFO2 "sitios-sfo" · 167.99.160.90 | 8101 | Activo |
| DiDi Aliado Tijuana · Aliado Zona Este | repo `mmrobeerto-ops/didialiado` (carpeta `docs/`, estática) | didialiadotijuana.com (GoDaddy) | DigitalOcean SFO2 "sitios-sfo" · 167.99.160.90 | — (nginx directo) | Activo |
| **Tetl Digital (sitio propio del estudio)** | este repo, carpeta `tetl/sitio/` (estática; ver `tetl/README.md`) | tetldigital.com (aureasystems.mx redirige aquí) | DigitalOcean SFO2 "sitios-sfo" · 167.99.160.90 | — (nginx directo) | Activo |

## Reto silencioso (TZANIX)
`bash deploy/servidor/activar-reto.sh` lo instala en todas las páginas `sitio-*`. Córrelo otra vez después de instalar una página nueva. Apagar: `touch /etc/tzanix/reto-apagado` · encender: `rm /etc/tzanix/reto-apagado`.

## Ver visitas de una página
`python3 /root/sitios-clientes/deploy/servidor/visitas.py <slug> [días]` — personas reales por día, origen y dispositivo (sin robots ni ataques).

## Página estática (solo HTML, de otro repo)
`bash deploy/servidor/instalar-estatico.sh <slug> <dominio> <repo_url> [carpeta]`. Se actualiza con `git -C /opt/sitios/<slug> pull`.

## Cliente nuevo, paso a paso
1. Crea un repo propio para el cliente (ejemplo: `bigs-lawn-`): su `PERFIL.md`, `setup_<cliente>.py`, fotos, logo y `cargar.sh`.
2. Agrega la fila arriba (usa el siguiente puerto libre: 8102, 8103…).
3. En el servidor: `sudo ADMIN_USER=<usuario> bash deploy/servidor/instalar-sitio.sh <slug> <dominio> <correo> <puerto>`.
4. Apunta el dominio (registro A) a la IP del servidor y carga sus datos con el `cargar.sh` de su repo.
