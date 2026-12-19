# Cómo se construyen las páginas de Tetl Digital

Las páginas `tetl/sitio/index.html`, `tetl/sitio/casos/*.html` y `tetl/sitio/en/**` **se generan** con estos scripts. Si editas el HTML a mano, el siguiente `construir.sh` lo sobrescribe: cambia el texto aquí.

| Archivo | Qué genera o contiene |
|---|---|
| `partials.py` | Encabezado, barra superior, menú y pie de página compartidos |
| `portada.py` | La portada (`tetl/sitio/index.html`) |
| `caso_aliado.py` / `caso_bigs.py` | Los estudios de caso |
| `i18n.py` + `en_tr.py` | La versión en inglés: `en_tr.py` es el diccionario español → inglés |
| `demo.json` / `demo_en.json` | Preguntas y respuestas de la demo del agente de IA |
| `brand2.json` | Trazos del logo (símbolo y palabra TETL) |
| `tetl/sitio/video/tetl-showreel*` | **El showreel de la portada**: video editado a partir del render de marca (dic 2026). No se genera con scripts: si se cambia, reemplaza los 4 archivos (mp4 completo y mp4/webm ligeros, todos con audio, y póster). El video fuente trae una línea verde en el borde derecho (x=1900): recortar con `crop=1872:1053:22:12` |
| `showreel/reel.html` + `render.js` | El showreel animado anterior (ya no se usa en la portada): `node tetl/_construir/showreel/render.js es` genera `tetl-animado*` en `tetl/sitio/video/` |
| `campana/` | Imágenes (`imagenes.js` + `piezas.html`) y videos verticales (`videos.js` + `anuncio.html`) de la campaña 2027 → `tetl/campana-2027/` |
| `showreel/objetos.html` + `objetos.js` | Los objetos 3D de los servicios: `node tetl/_construir/showreel/objetos.js` → `tetl/sitio/img/objetos/` |

Para regenerar todo:

```bash
bash tetl/_construir/construir.sh
```

Si agregas o cambias un texto en español, agrega su traducción en `en_tr.py`; `i18n.py` avisa qué textos quedaron sin traducir.

La configuración que no requiere regenerar (WhatsApp, correo, redes, enlaces de GitHub, sitio de Big's Lawn, agente real para la demo) está en `tetl/sitio/tetl.js`.
