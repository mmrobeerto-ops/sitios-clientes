# Tetl Digital · sitio del estudio (aureasystems.mx)

Página propia del estudio: portada, estudios de caso (Aliado Zona Este y Big's Lawn Service) y versión en inglés.
No usa el motor de `app/`: es HTML estático.

| Carpeta | Qué es |
|---|---|
| `tetl/sitio/` | **Lo que se publica**: páginas, `en/` (inglés), imágenes, video del showreel, `marca/` (logo, íconos, guía) |
| `tetl/_construir/` | Scripts que **generan** las páginas. Si cambias un texto, cámbialo aquí y regenera (ver su README) |

Regenerar todo después de un cambio de texto:

```bash
bash tetl/_construir/construir.sh
```

Datos de contacto, redes, GitHub de TZANIX/aether-core y el sitio de Big's Lawn se configuran sin regenerar en `tetl/sitio/tetl.js` (bloque `CONFIG`).

## Publicar en aureasystems.mx (servidor `sitios-sfo`)

1. En el DNS de `aureasystems.mx` (donde lo compraste), dos registros **A**:
   ```
   A   aureasystems.mx       →  167.99.160.90
   A   www.aureasystems.mx   →  167.99.160.90
   ```
2. En el servidor, como root, desde la copia de este repo:
   ```bash
   bash deploy/servidor/instalar-estatico.sh  tetl  aureasystems.mx  https://github.com/mmrobeerto-ops/sitios-clientes.git  tetl/sitio
   bash deploy/servidor/activar-reto.sh      # mete la página al reto silencioso de TZANIX
   ```
   Si el DNS todavía no apuntaba, vuelve a correr el primer comando cuando ya apunte y se activa el HTTPS.
3. Actualizar después de un cambio: `git -C /opt/sitios/tetl pull`.
4. Visitas: `python3 /root/sitios-clientes/deploy/servidor/visitas.py tetl`.

El instalador clona la rama principal (`main`): los cambios tienen que estar ahí antes de publicar.
