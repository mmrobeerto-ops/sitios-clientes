# Administración y cambios

**Qué incluye:** revisamos que la página funcione, la actualizamos y hacemos los cambios que el cliente pida por
WhatsApp (textos, precios, fotos, promociones). Define en la cotización **cuántos cambios al mes** incluye
(ej. hasta 4 cambios menores); lo que pase de eso se cotiza aparte.

## Cómo entra un cambio
1. El cliente lo pide por WhatsApp. Anótalo en su bitácora con la fecha (aunque sea pequeño: así se ve lo que se trabaja).
2. Hazlo en su repo (con Claude). Revisa en celular.
3. Publica:
   - Estática: `git -C /opt/sitios/SLUG pull`
   - Con motor: el `cargar.sh` de su repo, o desde su panel `/admin` si es algo que el panel permite.
4. Mándale captura o link al cliente y marca el cambio como hecho en su bitácora.

## Qué cuenta como "cambio menor"
Texto, precio, una foto, un horario, una promoción. **No** es cambio menor: una sección nueva, otro idioma,
otra página, rediseño. Eso es proyecto aparte.

## Cada mes
- Cuenta los cambios del mes en la bitácora (para el reporte y para cobrar los extra).
- Respaldos: los hace solos el servidor; el diagnóstico confirma que existen.
