"""Importa un respaldo de la Oficina desde la terminal del servidor (sin usar la página).

Lee el JSON de la entrada estándar, igual que Respaldo → Importar. Ejemplo, como root:

    cd /opt/oficina && cat respaldo.json | runuser -u oficina -- venv/bin/python -m oficina.importar

Se corre como el usuario 'oficina' para que la base siga siendo suya. Acepta el JSON tal cual
o comprimido con gzip y en base64 (lo que manda Claude para pegarlo en una sola línea).
"""
import base64
import binascii
import gzip
import json
import sys

from .main import create_app


def leer(texto: str) -> dict:
    t = texto.strip()
    if not t.startswith("{"):
        try:
            t = gzip.decompress(base64.b64decode("".join(t.split()), validate=True)).decode("utf-8")
        except (binascii.Error, OSError, ValueError):
            raise SystemExit("No entendí los datos: debe ser el JSON del respaldo o el texto que te mandó Claude.")
    try:
        data = json.loads(t.lstrip("﻿"))
    except ValueError:
        raise SystemExit("No es un respaldo válido (JSON).")
    if not isinstance(data, dict):
        raise SystemExit("No es un respaldo válido (JSON).")
    return data


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    db = argv[0] if argv else "/var/lib/oficina/oficina.db"
    data = leer(sys.stdin.read())
    n = create_app(db).state.importar(data)
    print("IMPORTADO ✓ " + (", ".join(f"{v} {k}" for k, v in n.items()) or "nada nuevo (ya estaba todo; se actualizaron los datos)"))


if __name__ == "__main__":
    main()
