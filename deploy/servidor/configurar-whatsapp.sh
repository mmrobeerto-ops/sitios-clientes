#!/usr/bin/env bash
# =============================================================================
#  configurar-whatsapp.sh — conecta el asistente de WhatsApp de una página ya instalada.
#
#     sudo bash deploy/servidor/configurar-whatsapp.sh  SLUG  DOMINIO
#  Ejemplo:
#     sudo bash deploy/servidor/configurar-whatsapp.sh  bigs  bigslawn.com
#
#  Pide las claves SIN mostrarlas y las guarda solo en /etc/sitios/SLUG.env (permiso 600).
#  Enter en una pregunta = deja lo que ya estaba. Se puede volver a correr.
#  Antes: actualizar la app con instalar-sitio.sh (instala la librería de Claude).
# =============================================================================
set -euo pipefail
SLUG="${1:-}"; DOMINIO="${2:-}"
[ -n "$SLUG" ] && [ -n "$DOMINIO" ] || { echo "Uso: sudo bash $0 SLUG DOMINIO"; exit 1; }
ENVF="/etc/sitios/$SLUG.env"
[ -f "$ENVF" ] || { echo "No existe $ENVF. Primero instala la página con instalar-sitio.sh"; exit 1; }

poner() {  # poner CLAVE valor → reemplaza o agrega la línea sin romper caracteres especiales
  python3 - "$ENVF" "$1" "$2" <<'PY'
import sys
ruta, k, v = sys.argv[1:4]
lineas = [l for l in open(ruta).read().splitlines() if not l.startswith(k + "=")] + [f"{k}={v}"]
open(ruta, "w").write("\n".join(lineas) + "\n")
PY
}
actual() { grep "^$1=" "$ENVF" | tail -1 | cut -d= -f2- || true; }
secreto() { local v; read -r -s -p "$2 (Enter = dejar igual): " v; echo; [ -n "$v" ] && poner "$1" "$v" || true; }
dato() { local v def="${3:-$(actual "$1")}"; read -r -p "$2 [$def]: " v; poner "$1" "${v:-$def}"; }
nueva() { python3 -c 'import secrets;print(secrets.token_urlsafe(18))'; }

echo "== WhatsApp del negocio"
echo "   1) 360dialog (recomendado: el dueño sigue usando WhatsApp Business en su celular — Coexistence)"
echo "   2) Meta Cloud API directo"
read -r -p "Proveedor [1]: " op
if [ "${op:-1}" = "2" ]; then
  poner WA_PROVIDER meta
  secreto WA_TOKEN "Token permanente de Meta (usuario del sistema)"
  dato WA_PHONE_NUMBER_ID "Phone number ID" ""
  secreto WA_APP_SECRET "App secret de la app de Meta"
else
  poner WA_PROVIDER 360dialog
  secreto WA_TOKEN "API key de 360dialog"
fi
echo "== Claude (console.anthropic.com → API keys)"
secreto ANTHROPIC_API_KEY "Clave de API de Anthropic"
echo "== Avisos al dueño por CORREO de cada cita y cotización (recomendado)"
echo "   Gmail: cuenta → Seguridad → Verificación en 2 pasos → Contraseñas de aplicación → crear una."
dato AGENT_OWNER_EMAIL "Correo donde le llegan los avisos" ""
dato SMTP_USER "Cuenta de Gmail que manda los avisos (puede ser la misma)" "$(actual AGENT_OWNER_EMAIL)"
[ -n "$(actual SMTP_HOST)" ] || poner SMTP_HOST smtp.gmail.com
[ -n "$(actual SMTP_PORT)" ] || poner SMTP_PORT 587
secreto SMTP_PASSWORD "Contraseña de aplicación de Gmail (16 letras)"
echo "== Avisos por WhatsApp (opcional): OTRO celular del dueño, con lada (ej. 19715550000). Vacío = no"
dato AGENT_OWNER_TEL "Otro celular para avisos" ""
dato AGENT_OWNER_TEMPLATE "Nombre de la plantilla aprobada para avisos (vacío = sin plantilla)" ""
[ -n "$(actual AGENT_MODEL)" ] || poner AGENT_MODEL claude-opus-5-5
[ -n "$(actual AGENT_EFFORT)" ] || poner AGENT_EFFORT low
[ -n "$(actual WA_VERIFY_TOKEN)" ] || poner WA_VERIFY_TOKEN "$(nueva)"
[ -n "$(actual WA_WEBHOOK_KEY)" ] || poner WA_WEBHOOK_KEY "$(nueva)"
poner AGENT_MOCK 0
chmod 600 "$ENVF"; chown root:root "$ENVF"

systemctl restart "sitio-$SLUG"
PUERTO="$(actual SITIO_PUERTO)"
for i in $(seq 1 20); do curl -fsS "http://127.0.0.1:$PUERTO/" >/dev/null 2>&1 && break; sleep 1; done

echo; echo "== Revisión"
for k in WA_PROVIDER WA_TOKEN WA_PHONE_NUMBER_ID WA_APP_SECRET ANTHROPIC_API_KEY AGENT_OWNER_EMAIL SMTP_USER SMTP_PASSWORD AGENT_OWNER_TEL AGENT_OWNER_TEMPLATE AGENT_MODEL; do
  v="$(actual $k)"
  if [ -z "$v" ]; then e="(vacío)"; elif [[ $k =~ ^(WA_PROVIDER|WA_PHONE_NUMBER_ID|AGENT_OWNER_TEL|AGENT_OWNER_TEMPLATE|AGENT_OWNER_EMAIL|SMTP_USER|AGENT_MODEL)$ ]]; then e="$v"; else e="✔ guardada"; fi
  printf "   %-20s %s\n" "$k" "$e"
done
systemctl is-active --quiet "sitio-$SLUG" && echo "   Página: activa ✔" || echo "   La página NO arrancó → journalctl -u sitio-$SLUG -n 30"

URL_WH="https://$DOMINIO/api/whatsapp/webhook?k=$(actual WA_WEBHOOK_KEY)"
if [ "$(actual WA_PROVIDER)" = "360dialog" ] && [ -n "$(actual WA_TOKEN)" ]; then
  echo; echo "== Registrando el webhook en 360dialog"
  if curl -fsS -X POST https://waba-v2.360dialog.io/v1/configs/webhook -H "D360-API-KEY: $(actual WA_TOKEN)" \
       -H "Content-Type: application/json" -d "{\"url\": \"$URL_WH\"}" >/dev/null; then
    echo "   Webhook registrado ✔"
  else
    echo "   No se pudo registrar solo: ponlo a mano en el panel de 360dialog (dato de abajo)."
  fi
fi
echo; echo "== Datos del webhook (360dialog o Meta → suscribir 'messages' y 'smb_message_echoes')"
echo "   URL:          $URL_WH"
echo "   Verify token: $(actual WA_VERIFY_TOKEN)   (solo lo pide Meta)"
echo; echo "Listo. Escríbele al número desde OTRO celular para probar. Las pláticas se ven en $DOMINIO/admin → 💬 WhatsApp."
