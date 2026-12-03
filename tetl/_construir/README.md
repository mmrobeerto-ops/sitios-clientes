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
| `showreel/reel.html` + `render.js` | El showreel: `node tetl/_construir/showreel/render.js es` (y `en`) genera los videos y el póster en `tetl/sitio/video/` |
| `showreel/objetos.html` + `objetos.js` | Los objetos 3D de los servicios: `node tetl/_construir/showreel/objetos.js` → `tetl/sitio/img/objetos/` |

Para regenerar todo:

```bash
bash tetl/_construir/construir.sh
```

Si agregas o cambias un texto en español, agrega su traducción en `en_tr.py`; `i18n.py` avisa qué textos quedaron sin traducir.

La configuración que no requiere regenerar (WhatsApp, correo, redes, enlaces de GitHub, sitio de Big's Lawn, agente real para la demo) está en `tetl/sitio/tetl.js`.
