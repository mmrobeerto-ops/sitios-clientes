#!/usr/bin/env bash
# activar-reto.sh — instala el reto silencioso de TZANIX en todas las páginas (sitio-*.conf) de este servidor.
# Se puede volver a correr (no duplica). Si nginx no acepta el cambio, regresa todo como estaba.
#   Apagar sin desinstalar:   touch /etc/tzanix/reto-apagado
#   Volver a encender:        rm /etc/tzanix/reto-apagado
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
[ "$(id -u)" -eq 0 ] || { echo "Córrelo como root."; exit 1; }
RESP=/root/nginx-antes-reto-$(date +%F-%H%M); mkdir -p "$RESP"; cp -a /etc/nginx/. "$RESP/"
[ -f /etc/nginx/tzanix-reto-ips.conf ] || : > /etc/nginx/tzanix-reto-ips.conf
cp "$SRC/nginx-reto-http.conf" /etc/nginx/conf.d/tzanix-reto.conf
mkdir -p /etc/nginx/snippets && cp "$SRC/nginx-reto-server.conf" /etc/nginx/snippets/tzanix-reto.conf
for f in /etc/nginx/sites-available/sitio-*.conf; do
  [ -f "$f" ] || continue
  grep -q "snippets/tzanix-reto.conf" "$f" && { echo "   ya estaba: $f"; continue; }
  # solo en el bloque HTTPS (listen 443), nunca en el de redirección http->https
  awk '{print} /listen[ \t]+443/ && !hecho {print "    include /etc/nginx/snippets/tzanix-reto.conf;   # reto silencioso TZANIX"; hecho=1} /^}/ {hecho=0}' "$f" > "$f.tmp" && mv "$f.tmp" "$f"
  echo "   reto en: $f"
done
if nginx -t 2>/dev/null; then
  systemctl reload nginx && echo "RETO INSTALADO ✓ (respaldo en $RESP)"
else
  echo "nginx no aceptó el cambio; regresando todo como estaba"; cp -a "$RESP/." /etc/nginx/; nginx -t && systemctl reload nginx; exit 1
fi
