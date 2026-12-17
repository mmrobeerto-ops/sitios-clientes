#!/usr/bin/env bash
# =============================================================================
#  mudar-dominio.sh — cambia el dominio de una página ESTÁTICA instalada con
#  instalar-estatico.sh, y deja el dominio viejo redirigiendo (301) al nuevo,
#  para no perder Google, los enlaces ya compartidos ni las vistas previas.
#
#  Uso (como root):
#     bash deploy/servidor/mudar-dominio.sh  SLUG  DOMINIO_NUEVO  DOMINIO_VIEJO
#  Ejemplo:
#     bash deploy/servidor/mudar-dominio.sh  tetl  tetldigital.com  aureasystems.mx
#
#  Antes: en el DNS del dominio nuevo, registros A  @ y www  →  IP de este servidor.
#  Los subdominios del viejo (ej. oficina.aureasystems.mx) no se tocan.
#  Se puede volver a correr.
# =============================================================================
set -euo pipefail
SLUG="${1:-}"; NUEVO="${2:-}"; VIEJO="${3:-}"
if [ -z "$SLUG" ] || [ -z "$NUEVO" ] || [ -z "$VIEJO" ]; then
  echo "Uso: bash $0 SLUG DOMINIO_NUEVO DOMINIO_VIEJO"; exit 1
fi
[[ "$SLUG" =~ ^[a-z0-9-]+$ ]] || { echo "El SLUG solo puede llevar minúsculas, números y guiones."; exit 1; }
for d in "$NUEVO" "$VIEJO"; do
  [[ "$d" =~ ^[a-z0-9.-]+\.[a-z]{2,}$ ]] || { echo "Dominio no válido: $d"; exit 1; }
done
[ "$(id -u)" -eq 0 ] || { echo "Córrelo como root."; exit 1; }

CONF="/etc/nginx/sites-available/sitio-$SLUG.conf"
REDIR="/etc/nginx/sites-available/redir-$SLUG.conf"
DIR="/opt/sitios/$SLUG"
[ -f "$CONF" ] || { echo "No existe $CONF. Instala primero con instalar-estatico.sh."; exit 1; }
[ -d "$DIR/.git" ] || { echo "No existe $DIR."; exit 1; }
RAIZ="$(awk '$1=="root"{gsub(";","",$2); print $2; exit}' "$CONF")"
[ -f "$RAIZ/index.html" ] || { echo "No encuentro la carpeta de la página ($RAIZ)."; exit 1; }

echo "==> Revisando que $NUEVO ya apunte aquí"
MI_IP="$(curl -4 -s --max-time 8 https://api.ipify.org || true)"
DNS_IP="$(getent ahostsv4 "$NUEVO" | awk 'NR==1{print $1}' || true)"
if [ -z "$MI_IP" ] || [ "$MI_IP" != "$DNS_IP" ]; then
  echo "   $NUEVO todavía no apunta a este servidor ($MI_IP; DNS dice: ${DNS_IP:-nada})."
  echo "   Agrega los registros A (@ y www → $MI_IP), espera unos minutos y vuelve a correr esto."
  exit 1
fi
WWW_IP="$(getent ahostsv4 "www.$NUEVO" | awk 'NR==1{print $1}' || true)"

echo "==> Actualizando la página"
git -C "$DIR" pull -q

RESPALDO="/root/respaldo-nginx-$SLUG-$(date +%Y%m%d-%H%M%S).conf"
cp "$CONF" "$RESPALDO"
echo "==> Respaldo de la configuración anterior: $RESPALDO"

cat > "$CONF" <<NGX
server {
    listen 80;
    listen [::]:80;
    server_name $NUEVO www.$NUEVO;

    root $RAIZ;
    index index.html;
    access_log /var/log/nginx/access.log;      # el vigilante de TZANIX lee este
    access_log /var/log/nginx/sitio-$SLUG.access.log;

    location = /v.gif { return 204; }          # contador de visitas de la página (visitas.py)
    location / { try_files \$uri \$uri/ =404; }
    location ~ /\. { deny all; }               # nunca servir .git, .env, etc.
}
NGX

# Dominio viejo → nuevo (301). Con HTTPS si ya tenía certificado.
cat > "$REDIR" <<NGX
server {
    listen 80;
    listen [::]:80;
    server_name $VIEJO www.$VIEJO;
    access_log /var/log/nginx/access.log;
    location / { return 301 https://$NUEVO\$request_uri; }
}
NGX
CERT="/etc/letsencrypt/live/$VIEJO"
if [ -f "$CERT/fullchain.pem" ]; then
  OPC=""; [ -f /etc/letsencrypt/options-ssl-nginx.conf ] && OPC="include /etc/letsencrypt/options-ssl-nginx.conf;"
  cat >> "$REDIR" <<NGX
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name $VIEJO www.$VIEJO;
    ssl_certificate $CERT/fullchain.pem;
    ssl_certificate_key $CERT/privkey.pem;
    $OPC
    access_log /var/log/nginx/access.log;
    location / { return 301 https://$NUEVO\$request_uri; }
}
NGX
else
  echo "   OJO: no encontré certificado de $VIEJO; la redirección será solo por http."
fi
ln -sf "$CONF" "/etc/nginx/sites-enabled/sitio-$SLUG.conf"
ln -sf "$REDIR" "/etc/nginx/sites-enabled/redir-$SLUG.conf"

if ! nginx -t; then
  echo "   nginx no aceptó la configuración. Regreso todo como estaba."
  cp "$RESPALDO" "$CONF"; rm -f "/etc/nginx/sites-enabled/redir-$SLUG.conf" "$REDIR"
  nginx -t && systemctl reload nginx
  exit 1
fi
systemctl reload nginx

echo "==> HTTPS para $NUEVO"
DOMS=(-d "$NUEVO"); [ "$WWW_IP" = "$MI_IP" ] && DOMS+=(-d "www.$NUEVO")
certbot --nginx "${DOMS[@]}" --redirect --agree-tos -n --register-unsafely-without-email --keep-until-expiring

# El reto silencioso de TZANIX vivía en la configuración anterior: se vuelve a poner.
if grep -q "tzanix-reto" "$RESPALDO" && [ -f "$(dirname "$0")/activar-reto.sh" ]; then
  echo "==> Reto silencioso de TZANIX"
  bash "$(dirname "$0")/activar-reto.sh"
fi

echo
echo "LISTO:"
echo "  https://$NUEVO   ← la página"
echo "  https://$VIEJO   → redirige a https://$NUEVO"
[ "$WWW_IP" = "$MI_IP" ] || echo "  OJO: www.$NUEVO todavía no apunta aquí; cuando apunte, vuelve a correr este comando."
