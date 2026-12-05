# Accesos: NOMBRE DEL NEGOCIO

**Aquí NO van contraseñas.** Solo dónde están. Todas viven en Bitwarden, carpeta `slug`.

| Acceso | URL | En Bitwarden | ¿De quién es la cuenta? |
|---|---|---|---|
| Panel de su página | https://dominio/admin | `slug` → Panel admin | Nuestra (se la damos al cliente) |
| Registrador del dominio | godaddy.com | `slug` → Dominio | Del cliente (nos dio acceso) |
| Meta Business / Ads | business.facebook.com | `slug` → Meta | Del cliente (somos socio) |
| Google Ads | ads.google.com | `slug` → Google Ads | Del cliente |
| Ficha de Google | business.google.com | `slug` → Google Business | Del cliente (somos administrador) |
| WhatsApp API / agente | — | `slug` → WhatsApp API | |
| Correo del negocio | | `slug` → Correo | |

En el servidor, las llaves de la página están en `/etc/sitios/slug.env` (solo root).
