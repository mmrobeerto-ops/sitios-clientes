#!/usr/bin/env bash
# =============================================================================
#  diagnostico.sh — revisa TODO el servidor en un solo paso y dice qué falla.
#  Solo lee: no reinicia, no borra, no cambia nada.
#
#  Uso (como root, en el servidor):
#     bash /root/sitios-clientes/deploy/servidor/diagnostico.sh
#     bash /root/sitios-clientes/deploy/servidor/diagnostico.sh bigs     # solo una página
#
#  Al final guarda el reporte en /root/diagnostico-FECHA.txt. Si algo sale mal,
#  copia el reporte completo y pégaselo a Claude con una línea de qué pasó.
#  El reporte no incluye contraseñas ni llaves.
# =============================================================================
SOLO="${1:-}"
OUT="/root/diagnostico-$(date +%F-%H%M).txt"
PROBLEMAS=()
mal() { PROBLEMAS+=("$1"); echo "   ✗ $1"; }
bien() { echo "   ✓ $1"; }

{
echo "=== DIAGNÓSTICO $(hostname) · $(date '+%F %T %Z') ==="
echo
echo "== Servidor"
MI_IP="$(curl -4 -s --max-time 6 https://api.ipify.org || echo '?')"
echo "   IP pública: $MI_IP · encendido: $(uptime -p 2>/dev/null)"
echo "   Carga: $(cut -d' ' -f1-3 /proc/loadavg) · CPUs: $(nproc)"
read -r _ MT MU _ < <(free -m | awk '/Mem:/{print $1,$2,$3,$7}')
MD="$(free -m | awk '/Mem:/{print $7}')"
echo "   Memoria: ${MU} MB usados de ${MT} MB (libres de verdad: ${MD} MB)"
[ "${MD:-999}" -lt 100 ] && mal "Casi sin memoria (${MD} MB libres)"
for d in / /var; do
  P="$(df -P "$d" | awk 'NR==2{gsub("%","",$5);print $5}')"
  echo "   Disco $d: ${P}% usado ($(df -Ph "$d" | awk 'NR==2{print $4}') libres)"
  [ "${P:-0}" -ge 90 ] && mal "Disco $d al ${P}%"
done
[ -f /var/run/reboot-required ] && echo "   (Ubuntu pide reiniciar por actualizaciones; no es urgente)"

echo
echo "== nginx"
if systemctl is-active --quiet nginx; then bien "nginx corriendo"; else mal "nginx APAGADO"; fi
if T="$(nginx -t 2>&1)"; then bien "configuración de nginx válida"; else mal "nginx -t falla"; echo "$T" | sed 's/^/      /'; fi

echo
echo "== Páginas"
shopt -s nullglob
for CONF in /etc/nginx/sites-available/sitio-*.conf; do
  SLUG="$(basename "$CONF" .conf)"; SLUG="${SLUG#sitio-}"
  [ -n "$SOLO" ] && [ "$SOLO" != "$SLUG" ] && continue
  DOM="$(awk '/server_name/{print $2; exit}' "$CONF" | tr -d ';')"
  PUERTO="$(grep -o 'proxy_pass http://127.0.0.1:[0-9]*' "$CONF" | head -1 | grep -o '[0-9]*$')"
  echo
  echo "-- $SLUG · $DOM · $([ -n "$PUERTO" ] && echo "motor, puerto $PUERTO" || echo "estática")"
  [ -L "/etc/nginx/sites-enabled/sitio-$SLUG.conf" ] || mal "$SLUG: no está activada en nginx (falta el enlace en sites-enabled)"

  # DNS
  DNS="$(getent ahostsv4 "$DOM" | awk 'NR==1{print $1}')"
  if [ "$DNS" = "$MI_IP" ]; then bien "DNS apunta aquí ($DNS)"; else mal "$SLUG: el DNS de $DOM apunta a '${DNS:-nada}', no a $MI_IP"; fi

  # El programa de la página (solo las que usan el motor)
  if [ -n "$PUERTO" ]; then
    if systemctl is-active --quiet "sitio-$SLUG"; then bien "servicio sitio-$SLUG corriendo"
    else mal "$SLUG: el servicio sitio-$SLUG está APAGADO"; journalctl -u "sitio-$SLUG" -n 15 --no-pager 2>/dev/null | sed 's/^/      /'; fi
    L="$(curl -s -o /dev/null --max-time 6 -w '%{http_code}' "http://127.0.0.1:$PUERTO/")"
    [ "$L" = "200" ] && bien "la app responde por dentro (200)" || mal "$SLUG: la app no responde por dentro (código $L)"
    E="$(journalctl -u "sitio-$SLUG" --since '-24h' -p err --no-pager -q 2>/dev/null | tail -5)"
    [ -n "$E" ] && { echo "   Errores de las últimas 24 h:"; echo "$E" | sed 's/^/      /'; }
    # Copia de seguridad
    BK="$(find "/var/backups/sitios/$SLUG" -maxdepth 1 -name 'sitio-*.db' -printf '%T@ %p\n' 2>/dev/null | sort -nr | awk 'NR==1{print $2}')"
    if [ -z "$BK" ]; then mal "$SLUG: no hay copias de seguridad en /var/backups/sitios/$SLUG"
    else H=$(( ( $(date +%s) - $(stat -c %Y "$BK") ) / 3600 )); [ "$H" -le 30 ] && bien "última copia hace ${H} h" || mal "$SLUG: la última copia tiene ${H} h"; fi
  else
    RAIZ="$(awk '/^[[:space:]]*root /{print $2; exit}' "$CONF" | tr -d ';')"
    [ -n "$RAIZ" ] && { [ -f "$RAIZ/index.html" ] && bien "archivos en $RAIZ" || mal "$SLUG: no existe $RAIZ/index.html"; }
  fi

  # Lo que ve un visitante
  R="$(curl -s -o /dev/null --max-time 10 -w '%{http_code} %{time_total}' "https://$DOM/")"
  C="${R%% *}"; S="${R##* }"
  if [ "$C" = "200" ]; then bien "https://$DOM responde 200 en ${S}s"
  elif [ "$C" = "000" ]; then mal "$SLUG: https://$DOM no contesta (sin conexión, DNS o certificado)"
  else mal "$SLUG: https://$DOM responde con error $C"; fi

  # Certificado HTTPS
  CERT="/etc/letsencrypt/live/$DOM/cert.pem"
  if [ -f "$CERT" ]; then
    FIN="$(openssl x509 -enddate -noout -in "$CERT" | cut -d= -f2)"
    DIAS=$(( ( $(date -d "$FIN" +%s) - $(date +%s) ) / 86400 ))
    [ "$DIAS" -ge 14 ] && bien "certificado HTTPS vence en $DIAS días" || mal "$SLUG: el certificado HTTPS vence en $DIAS días"
  else mal "$SLUG: no hay certificado HTTPS para $DOM"; fi

  # Versión del código
  [ -d "/opt/sitios/$SLUG/.git" ] && echo "   Código: $(git -C "/opt/sitios/$SLUG" log -1 --format='%h %ad %s' --date=short 2>/dev/null | cut -c1-90)"
done

if [ -f /etc/systemd/system/oficina.service ] && [ -z "$SOLO" ]; then
  echo
  echo "-- Oficina de Tetl (panel privado)"
  if systemctl is-active --quiet oficina; then bien "servicio oficina corriendo"; else mal "La oficina está APAGADA (systemctl restart oficina)"; fi
  OB="$(find /var/backups/oficina -maxdepth 1 -name 'oficina-*.db' -printf '%T@ %p\n' 2>/dev/null | sort -nr | awk 'NR==1{print $2}')"
  if [ -z "$OB" ]; then mal "La oficina no tiene copias en /var/backups/oficina"
  else H=$(( ( $(date +%s) - $(stat -c %Y "$OB") ) / 3600 )); [ "$H" -le 30 ] && bien "última copia de la oficina hace ${H} h" || mal "La última copia de la oficina tiene ${H} h"; fi
fi

echo
echo "== Renovación automática de HTTPS"
if systemctl list-timers 2>/dev/null | grep -q certbot; then bien "certbot.timer activo"; else mal "No está programada la renovación de certificados (certbot.timer)"; fi

echo
echo "== TZANIX"
[ -f /etc/tzanix/reto-apagado ] && echo "   Reto silencioso: APAGADO (existe /etc/tzanix/reto-apagado)" || echo "   Reto silencioso: encendido"
systemctl list-units --type=service --all --no-legend 2>/dev/null | grep -iE 'tzanix|guard|aether' | awk '{print "   "$1" · "$3"/"$4}'

echo
echo "== Últimos errores de nginx"
tail -n 8 /var/log/nginx/error.log 2>/dev/null | cut -c1-220 | sed 's/^/   /'

echo
echo "== Visitas a todas las páginas en la última hora: $(awk -v d="$(date -d '-1 hour' '+%d/%b/%Y:%H')" '$4 ~ d' /var/log/nginx/access.log 2>/dev/null | wc -l) peticiones"

echo
if [ ${#PROBLEMAS[@]} -eq 0 ]; then
  echo "=== RESULTADO: TODO BIEN ✓"
else
  echo "=== RESULTADO: ${#PROBLEMAS[@]} PROBLEMA(S)"
  for p in "${PROBLEMAS[@]}"; do echo "   • $p"; done
  echo
  echo "Qué hacer: busca el problema en operacion/FALLAS.md o pega este reporte completo a Claude."
fi
} 2>&1 | tee "$OUT"
echo
echo "(Reporte guardado en $OUT)"
