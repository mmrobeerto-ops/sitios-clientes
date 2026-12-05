#!/usr/bin/env bash
# =============================================================================
#  instalar-oficina.sh — instala la Oficina de Tetl (panel privado del estudio:
#  clientes, servicios, checklist, bitácora, cobros, tarifas y guías).
#
#  Uso (como root, desde la copia del repo en el servidor):
#     bash /root/sitios-clientes/deploy/servidor/instalar-oficina.sh  DOMINIO  CORREO  [PUERTO]
#  Ejemplo:
#     bash /root/sitios-clientes/deploy/servidor/instalar-oficina.sh  oficina.aureasystems.mx  tu@correo.com
#
#  Antes: en el DNS de aureasystems.mx, un registro A  oficina → 167.99.160.90
#
#  Qué deja listo:
#   - la app en /opt/oficina (código del repo, SIN datos)
#   - los datos en /var/lib/oficina/oficina.db  ← solo viven en el servidor, nunca en GitHub
#   - usuario y contraseña en /etc/oficina.env (solo root); la contraseña se muestra UNA vez
#   - servicio systemd "oficina", nginx con HTTPS y copia diaria (30 días) en /var/backups/oficina
#  Se puede volver a correr para actualizar: no toca los datos ni la contraseña.
#  Usuario (por omisión "admin"):  OFICINA_USER=martin bash .../instalar-oficina.sh ...
# =============================================================================
set -euo pipefail

DOMINIO="${1:-}"; CORREO="${2:-}"; PUERTO="${3:-8100}"
OFI_USER="${OFICINA_USER:-admin}"
if [ -z "$DOMINIO" ] || [ -z "$CORREO" ]; then
  echo "Uso: bash $0 DOMINIO CORREO [PUERTO]   (ej. oficina.aureasystems.mx tu@correo.com)"; exit 1
fi
[[ "$PUERTO" =~ ^[0-9]+$ ]] || { echo "PUERTO debe ser un número."; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "Córrelo como root."; exit 1; }

SRC="$(cd "$(dirname "$0")/../.." && pwd)"
[ -f "$SRC/oficina/main.py" ] || { echo "No encuentro $SRC/oficina/main.py (¿hiciste git pull?)"; exit 1; }
APP="/opt/oficina"; DATA="/var/lib/oficina"; ENVF="/etc/oficina.env"; BK="/var/backups/oficina"

if ss -ltn 2>/dev/null | grep -q "127.0.0.1:$PUERTO " && ! systemctl is-active --quiet oficina; then
  echo "El puerto $PUERTO ya lo usa otro programa. Elige otro: ... $DOMINIO $CORREO 8190"; exit 1
fi

echo "==> Paquetes"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-venv nginx certbot python3-certbot-nginx sqlite3 curl >/dev/null

echo "==> Usuario de sistema 'oficina'"
id -u oficina >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin oficina

echo "==> Copiando la app a $APP"
mkdir -p "$APP" "$DATA" "$BK"
for d in oficina operacion; do
  rm -rf "$APP/$d.nuevo"; cp -r "$SRC/$d" "$APP/$d.nuevo"
  find "$APP/$d.nuevo" -name "__pycache__" -prune -exec rm -rf {} +
  rm -rf "$APP/$d"; mv "$APP/$d.nuevo" "$APP/$d"
done
cp "$SRC/requirements.txt" "$APP/requirements.txt"
[ -d "$APP/venv" ] || python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install -q --upgrade pip
"$APP/venv/bin/pip" install -q -r "$APP/requirements.txt"

NUEVA_PASS=""
if [ ! -f "$ENVF" ]; then
  echo "==> Creando $ENVF (usuario y contraseña nuevos)"
  rnd() { openssl rand -base64 48 | tr -d '/+=\n' | cut -c1-"$1"; }
  NUEVA_PASS="$(rnd 18)"
  cat > "$ENVF" <<EOF
OFICINA_DB_PATH=$DATA/oficina.db
OFICINA_GUIAS=$APP/operacion
OFICINA_USER=$OFI_USER
OFICINA_PASSWORD=$NUEVA_PASS
OFICINA_SECRET=$(rnd 48)
EOF
else
  echo "==> $ENVF ya existe: se conserva la contraseña"
fi
chmod 600 "$ENVF"; chown root:root "$ENVF"
chown -R oficina:oficina "$DATA"

echo "==> Servicio systemd 'oficina'"
cat > /etc/systemd/system/oficina.service <<EOF
[Unit]
Description=Oficina de Tetl (panel privado)
After=network.target

[Service]
User=oficina
Group=oficina
EnvironmentFile=$ENVF
WorkingDirectory=$APP
ExecStart=$APP/venv/bin/uvicorn --factory oficina.main:create_app --host 127.0.0.1 --port $PUERTO --proxy-headers --forwarded-allow-ips 127.0.0.1
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=$DATA

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable oficina >/dev/null
systemctl restart oficina

echo "==> nginx para $DOMINIO"
CONF="/etc/nginx/sites-available/oficina.conf"
if [ ! -f "$CONF" ]; then
  cat > "$CONF" <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name $DOMINIO;

    access_log /var/log/nginx/access.log;      # el vigilante de TZANIX lee este
    access_log /var/log/nginx/oficina.access.log;
    client_max_body_size 5m;

    location / {
        proxy_pass http://127.0.0.1:$PUERTO;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$remote_addr;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 60s;
    }
}
EOF
  ln -sf "$CONF" /etc/nginx/sites-enabled/oficina.conf
fi
nginx -t
systemctl reload nginx

echo "==> HTTPS"
MI_IP="$(curl -4 -s --max-time 8 https://api.ipify.org || true)"
DNS_IP="$(getent ahostsv4 "$DOMINIO" | awk 'NR==1{print $1}' || true)"
if [ -n "$MI_IP" ] && [ "$MI_IP" = "$DNS_IP" ]; then
  certbot --nginx -d "$DOMINIO" --redirect -m "$CORREO" --agree-tos -n --keep-until-expiring
  URL="https://$DOMINIO"
else
  echo "   OJO: $DOMINIO todavía no apunta a este servidor ($MI_IP; DNS dice: ${DNS_IP:-nada})."
  echo "   Crea el registro A y vuelve a correr este mismo comando. No entres sin HTTPS."
  URL="http://$DOMINIO"
fi

echo "==> Copia de seguridad diaria (3:40 am, se guardan 30 días)"
cat > /etc/cron.d/oficina <<EOF
40 3 * * * root sqlite3 $DATA/oficina.db ".backup '$BK/oficina-\$(date +\%F).db'" && find $BK -type f -mtime +30 -delete
EOF

sleep 2
if curl -s --max-time 5 -o /dev/null -w "%{http_code}" "http://127.0.0.1:$PUERTO/login" | grep -q 200; then
  echo "==> La oficina responde bien"
else
  echo "==> No responde todavía. Revisa:  journalctl -u oficina -n 50"
fi

echo
echo "LISTO."
echo "  Oficina:  $URL"
echo "  Usuario:  $(grep '^OFICINA_USER=' "$ENVF" | cut -d= -f2)"
if [ -n "$NUEVA_PASS" ]; then
  echo "  Contraseña: $NUEVA_PASS   ← guárdala en Bitwarden YA; no se vuelve a mostrar (está en $ENVF)"
fi
