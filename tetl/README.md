# Tetl Digital · sitio del estudio (tetldigital.com)

Página propia del estudio: portada, estudios de caso (Aliado Zona Este y Big's Lawn Service) y versión en inglés.
No usa el motor de `app/`: es HTML estático.

| Carpeta | Qué es |
|---|---|
| `tetl/sitio/` | **Lo que se publica**: páginas, `en/` (inglés), imágenes, video del showreel, `marca/` (logo, íconos, guía) |
| `tetl/_construir/` | Scripts que **generan** las páginas. Si cambias un texto, cámbialo aquí y regenera (ver su README) |
| `tetl/campana-2027/` | **Campaña de publicidad 2027** para conseguir clientes nuevos: plan, imágenes y videos (no se publica en la página) |

Regenerar todo después de un cambio de texto:

```bash
bash tetl/_construir/construir.sh
```

Datos de contacto, redes, GitHub de TZANIX/aether-core y el sitio de Big's Lawn se configuran sin regenerar en `tetl/sitio/tetl.js` (bloque `CONFIG`).

## Publicar en tetldigital.com (servidor `sitios-sfo`)

1. En el DNS de `tetldigital.com` (donde lo compraste), dos registros **A**:
   ```
   A   @     →  167.99.160.90
   A   www   →  167.99.160.90
   ```
2. En el servidor, como root, desde la copia de este repo:
   ```bash
   bash deploy/servidor/instalar-estatico.sh  tetl  tetldigital.com  https://github.com/mmrobeerto-ops/sitios-clientes.git  tetl/sitio
   bash deploy/servidor/activar-reto.sh      # mete la página al reto silencioso de TZANIX
   ```
   Si el DNS todavía no apuntaba, vuelve a correr el primer comando cuando ya apunte y se activa el HTTPS.

   **Mudanza desde aureasystems.mx (diciembre 2026):** como la página ya estaba instalada con el dominio viejo, se usa
   `bash deploy/servidor/mudar-dominio.sh tetl tetldigital.com aureasystems.mx`. Deja la página en el dominio nuevo
   y `aureasystems.mx` redirigiendo (301) a `tetldigital.com`. `oficina.aureasystems.mx` sigue igual.
3. Actualizar después de un cambio: `git -C /opt/sitios/tetl pull`.
4. Visitas: `python3 /root/sitios-clientes/deploy/servidor/visitas.py tetl`.

El instalador clona la rama principal (`main`): los cambios tienen que estar ahí antes de publicar.
