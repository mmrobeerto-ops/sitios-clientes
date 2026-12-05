# Si algo falla

Primero **no adivines**: corre el diagnóstico. Dice en un minuto qué está mal y no cambia nada.

```bash
ssh root@167.99.160.90
bash /root/sitios-clientes/deploy/servidor/diagnostico.sh
```

Para revisar una sola página, agrega su slug al final (`... diagnostico.sh bigs`).
Al terminar guarda el reporte en `/root/diagnostico-FECHA.txt`.

Busca abajo el problema que marcó (✗). Si no está aquí o no se arregla, **pásale el reporte a Claude**
(ver el final de esta página).

> El servidor tiene la copia del repo en `/root/sitios-clientes`. Si no existe, clónalo:
> `git clone https://github.com/mmrobeerto-ops/sitios-clientes.git /root/sitios-clientes`.
> Para tener la última versión de los scripts: `git -C /root/sitios-clientes pull`.

---

## Tabla rápida

| Lo que ves | Causa más común | Ve a |
|---|---|---|
| No abre **ninguna** página | El servidor o nginx están apagados | [A](#a-no-abre-ninguna-página) |
| Una página dice **502 Bad Gateway** | Su programa (motor) se apagó | [B](#b-502-bad-gateway-en-una-página) |
| "La conexión no es privada" / candado roto | Certificado HTTPS vencido | [C](#c-certificado-https-vencido) |
| La página no existe / dominio no encontrado | DNS cambiado o dominio vencido | [D](#d-dominio-o-dns) |
| Todo lento o errores raros, disco al 90 %+ | Disco lleno | [E](#e-disco-lleno) |
| Subí un cambio y no se ve | Falta `git pull` o es caché | [F](#f-un-cambio-no-se-ve) |
| No llegan cotizaciones o reservas | Error en el motor | [G](#g-no-llegan-cotizaciones-o-reservas) |
| Olvidé la contraseña del panel admin | — | [H](#h-contraseña-del-panel) |
| Se borraron datos o fotos | — | [I](#i-recuperar-datos-de-una-copia) |
| Visitantes reales ven "429" o una pantalla de revisión | Límite de velocidad o reto de TZANIX | [J](#j-visitantes-bloqueados-429-o-reto) |
| El agente de IA no contesta en WhatsApp | Token, saldo o webhook | [K](#k-el-agente-de-ia-no-contesta) |
| Creo que nos hackearon | — | [L](#l-sospecha-de-hackeo) |
| Se perdió el servidor completo | — | [M](#m-se-perdió-el-servidor) |

---

## A. No abre ninguna página
1. ¿Entra el SSH? `ssh root@167.99.160.90`
   - **No entra:** entra a DigitalOcean → Droplets → `sitios-sfo`. Si está apagado, **Power On**.
     Si está encendido pero no responde, usa **Access → Launch Droplet Console** o **Power Cycle**.
2. Ya dentro:
   ```bash
   systemctl status nginx --no-pager
   nginx -t                      # ¿la configuración está bien?
   systemctl restart nginx
   ```
3. Si `nginx -t` marca un archivo con error, ese archivo es el problema (normalmente el último que se editó).
   Pásale el error a Claude antes de borrar nada.

## B. 502 Bad Gateway en una página
El programa de esa página está apagado (solo pasa en páginas con motor: `bigs`, etc.).
```bash
systemctl status sitio-SLUG --no-pager
journalctl -u sitio-SLUG -n 50 --no-pager     # el porqué
systemctl restart sitio-SLUG
```
Si vuelve a caer, el porqué está en el `journalctl`: pégaselo a Claude.

## C. Certificado HTTPS vencido
```bash
certbot renew
systemctl reload nginx
systemctl list-timers | grep certbot           # debe aparecer: renueva solo
```
Si `certbot renew` falla, casi siempre es porque el DNS ya no apunta al servidor (ver D).

## D. Dominio o DNS
```bash
getent ahostsv4 DOMINIO          # debe dar 167.99.160.90
```
- Da otra IP o nada: entra a donde vive el DNS del dominio (GoDaddy, o **Cloudflare** si los servidores de nombres dicen `cloudflare.com`, como `aureasystems.mx`) → DNS → registros **A** de `@` y `www` → `167.99.160.90`.
  Tarda de minutos a unas horas.
- El dominio **venció**: renuévalo en GoDaddy ya. Después de unos días se puede perder para siempre.

## E. Disco lleno
```bash
df -h /
du -xh /var --max-depth=2 2>/dev/null | sort -h | tail -15   # qué ocupa más
journalctl --vacuum-size=200M                                # limpia registros viejos del sistema
apt-get clean                                                # limpia instaladores descargados
```
No borres nada de `/var/lib/sitios` (son los datos de los clientes) ni de `/var/backups/sitios`.

## F. Un cambio no se ve
```bash
git -C /opt/sitios/SLUG pull          # páginas estáticas (tetl, didialiado)
```
Páginas con motor: `git -C /root/sitios-clientes pull` y vuelve a correr su `instalar-sitio.sh` con los mismos datos
(no toca contraseñas ni datos). Si en el servidor ya está y aun así no se ve: abre la página en ventana de incógnito
(es caché del navegador).

## G. No llegan cotizaciones o reservas
```bash
journalctl -u sitio-SLUG --since "-2h" --no-pager | tail -40
```
Prueba tú mismo el formulario y mira qué sale ahí. Pásale el resultado a Claude.

## H. Contraseña del panel
Está en el servidor, solo root la puede leer (y debe estar también en Bitwarden):
```bash
grep ADMIN /etc/sitios/SLUG.env
```

## I. Recuperar datos de una copia
Hay una copia diaria a las 3:30 am, de los últimos 14 días.
```bash
ls -lh /var/backups/sitios/SLUG/                       # elige la fecha
systemctl stop sitio-SLUG
cp /var/lib/sitios/SLUG/sitio.db /root/sitio-SLUG-antes-de-restaurar.db     # por si acaso
cp /var/backups/sitios/SLUG/sitio-AAAA-MM-DD.db /var/lib/sitios/SLUG/sitio.db
chown sitios:sitios /var/lib/sitios/SLUG/sitio.db
systemctl start sitio-SLUG
```
Fotos: `tar xzf /var/backups/sitios/SLUG/uploads-AAAA-MM-DD.tgz -C /var/lib/sitios/SLUG` y luego
`chown -R sitios:sitios /var/lib/sitios/SLUG/uploads`.

## J. Visitantes bloqueados (429 o reto)
- Apagar el reto silencioso de TZANIX para todas las páginas: `touch /etc/tzanix/reto-apagado`
  (volver a encender: `rm /etc/tzanix/reto-apagado`).
- Si es "429 Too Many Requests", es el límite de velocidad por IP. Pásale a Claude la IP y la hora:
  `grep " 429 " /var/log/nginx/access.log | tail -20`.

## K. El agente de IA no contesta
Revisa en este orden:
1. **Meta / WhatsApp:** en business.facebook.com → WhatsApp Manager: que el número esté activo, sin bloqueos, y con método de pago.
2. **Token de WhatsApp:** los tokens temporales vencen a las 24 h. Debe ser un token permanente de usuario del sistema.
3. **Saldo de la IA:** la cuenta de la API del modelo tiene saldo.
4. **El programa:** su servicio y su registro (`systemctl status …` / `journalctl -u … -n 50`), donde esté instalado.
Anota en la ficha del cliente dónde corre su agente y cómo se llama su servicio, para encontrarlo rápido.

## L. Sospecha de hackeo
1. **No borres nada** (son las pruebas).
2. Cambia la contraseña del panel del cliente (edita `/etc/sitios/SLUG.env` y `systemctl restart sitio-SLUG`)
   y la de la cuenta afectada (GoDaddy, Meta…).
3. Corre el diagnóstico y pásale a Claude el reporte con:
   ```bash
   last -n 20                         # quién entró por SSH
   journalctl -u ssh --since "-24h" --no-pager | grep -i accepted
   git -C /opt/sitios/SLUG status     # ¿alguien cambió archivos?
   ```

## M. Se perdió el servidor
Todo se puede rearmar porque el código vive en GitHub. Lo que **no** está en GitHub son los datos de las páginas
con motor (`/var/lib/sitios`) y sus copias, que viven en el mismo servidor.
- **Prevención (hazlo ya):** activa **Backups** en DigitalOcean para `sitios-sfo` (copia semanal de todo el
  servidor, cuesta 20 % del precio del droplet). Sin eso, si el servidor se pierde, se pierden las cotizaciones y
  fotos de los clientes.
- Para rearmar: servidor Ubuntu nuevo → clona este repo → `instalar-sitio.sh` / `instalar-estatico.sh` de cada fila
  de `CLIENTES.md` → cambia los registros A al nuevo IP → restaura los datos de la copia (sección I).

---

## Qué mandarle a Claude

Pega esto (cambia lo de mayúsculas):

```
Falla en el servidor sitios-sfo.
Qué pasa: LA PÁGINA DE BIGS DA ERROR 502 DESDE HOY 9 AM.
Qué hice: NADA / REINICIÉ / SUBÍ UN CAMBIO.
Reporte del diagnóstico:
(pega aquí todo lo que imprimió diagnostico.sh)
```

Si Claude pide más, normalmente será uno de estos (todos solo leen):
```bash
journalctl -u sitio-SLUG -n 100 --no-pager
tail -n 50 /var/log/nginx/error.log
cat /etc/nginx/sites-available/sitio-SLUG.conf
```
**No pegues** el contenido de `/etc/sitios/*.env` ni contraseñas: Claude nunca las necesita para encontrar la falla.
