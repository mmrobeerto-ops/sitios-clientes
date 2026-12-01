#!/usr/bin/env bash
# =============================================================================
#  instalar-estatico.sh — publica una página ESTÁTICA (HTML) de un repo de GitHub
#  en este servidor, con nginx + HTTPS + las cabeceras de seguridad del servidor.
#
#  Uso (como root):
#     bash deploy/servidor/instalar-estatico.sh  SLUG  DOMINIO  REPO_URL  [CARPETA]
#  Ejemplo:
#     bash deploy/servidor/instalar-estatico.sh  didialiado  didialiadotijuana.com \
#          https://github.com/mmrobeerto-ops/didialiado.git  docs
#
#  - El código queda en /opt/sitios/SLUG (clon del repo). Se sirve solo CARPETA.
#  - Actualizar después:  git -C /opt/sitios/SLUG pull
#  - nginx escribe en /var/log/nginx/access.log, que lee el vigilante de TZANIX.
#  Se puede volver a correr: no rompe nada y activa HTTPS si el DNS ya apunta aquí.
# =============================================================================
set -euo pipefail
SLUG="${1:-}"; DOMINIO="${2:-}"; REPO="${3:-}"; CARPETA="${4:-.}"
if [ -z "$SLUG" ] || [ -z "$DOMINIO" ] || [ -z "$REPO" ]; then
  echo "Uso: bash $0 SLUG DOMINIO REPO_URL [CARPETA]"; exit 1
fi
[[ "$SLUG" =~ ^[a-z0-9-]+$ ]] || { echo "El SLUG solo puede llevar minúsculas, números y guiones."; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "Córrelo como root."; exit 1; }

DIR="/opt/sitios/$SLUG"
echo "==> Código en $DIR"
mkdir -p /opt/sitios
if [ -d "$DIR/.git" ]; then git -C "$DIR" pull -q; else git clone -q "$REPO" "$DIR"; fi
RAIZ="$(cd "$DIR/$CARPETA" && pwd)"
[ -f "$RAIZ/index.html" ] || { echo "No encuentro $RAIZ/index.html"; exit 1; }

echo "==> nginx para $DOMINIO"
CONF="/etc/nginx/sites-available/sitio-$SLUG.conf"
if [ ! -f "$CONF" ]; then
  cat > "$CONF" <<NGX
server {
    listen 80;
    listen [::]:80;
    server_name $DOMINIO www.$DOMINIO;

    root $RAIZ;
    index index.html;
    access_log /var/log/nginx/access.log;      # el vigilante de TZANIX lee este
    access_log /var/log/nginx/sitio-$SLUG.access.log;

    location = /v.gif { return 204; }          # contador de visitas de la página (visitas.py)
    location / { try_files \$uri \$uri/ =404; }
    location ~ /\. { deny all; }               # nunca servir .git, .env, etc.
}
NGX
  ln -sf "$CONF" "/etc/nginx/sites-enabled/sitio-$SLUG.conf"
fi
nginx -t
systemctl reload nginx

echo "==> HTTPS"
MI_IP="$(curl -4 -s --max-time 8 https://api.ipify.org || true)"
DNS_IP="$(getent ahostsv4 "$DOMINIO" | awk 'NR==1{print $1}' || true)"
if [ -n "$MI_IP" ] && [ "$MI_IP" = "$DNS_IP" ]; then
  DOMS=(-d "$DOMINIO")
  WWW_IP="$(getent ahostsv4 "www.$DOMINIO" | awk 'NR==1{print $1}' || true)"
  [ "$WWW_IP" = "$MI_IP" ] && DOMS+=(-d "www.$DOMINIO")
  certbot --nginx "${DOMS[@]}" --redirect --agree-tos -n --register-unsafely-without-email --keep-until-expiring
  echo "LISTO: https://$DOMINIO"
else
  echo "   OJO: $DOMINIO todavía no apunta a este servidor ($MI_IP; DNS dice: ${DNS_IP:-nada})."
  echo "   Cambia el registro A y vuelve a correr este mismo comando para activar HTTPS."
  echo "LISTO (sin HTTPS todavía): http://$DOMINIO"
fi
