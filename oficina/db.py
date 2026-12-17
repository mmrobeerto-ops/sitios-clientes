"""Base de datos de la oficina (SQLite). Una conexión por operación; sin ORM."""
import sqlite3
import threading
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS clientes (
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  nombre TEXT NOT NULL,
  contacto TEXT DEFAULT '', telefono TEXT DEFAULT '', correo TEXT DEFAULT '', ciudad TEXT DEFAULT '',
  idioma TEXT DEFAULT '', desde TEXT DEFAULT '', estado TEXT DEFAULT 'activo',
  dominio TEXT DEFAULT '', dominio_vence TEXT DEFAULT '', registrador TEXT DEFAULT '',
  repo TEXT DEFAULT '', servidor TEXT DEFAULT '', tipo_pagina TEXT DEFAULT '', panel_url TEXT DEFAULT '',
  notas TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS accesos (
  id INTEGER PRIMARY KEY,
  cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
  nombre TEXT NOT NULL, url TEXT DEFAULT '', usuario TEXT DEFAULT '', donde TEXT DEFAULT '', dueno TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS servicios (
  id INTEGER PRIMARY KEY,
  cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
  servicio TEXT NOT NULL, tipo TEXT NOT NULL DEFAULT 'mensual',
  precio REAL DEFAULT 0, moneda TEXT DEFAULT 'MXN', desde TEXT DEFAULT '', estado TEXT DEFAULT 'activo', notas TEXT DEFAULT '',
  tarifa TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tareas (
  id INTEGER PRIMARY KEY,
  cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
  servicio_id INTEGER REFERENCES servicios(id) ON DELETE CASCADE,
  texto TEXT NOT NULL, hecho INTEGER DEFAULT 0, orden INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS trabajos (
  id INTEGER PRIMARY KEY,
  cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
  fecha TEXT NOT NULL, descripcion TEXT NOT NULL, tipo TEXT DEFAULT '', minutos INTEGER DEFAULT 0, cobrable INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cobros (
  id INTEGER PRIMARY KEY,
  cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
  fecha TEXT NOT NULL, concepto TEXT NOT NULL, monto REAL DEFAULT 0, moneda TEXT DEFAULT 'MXN',
  pagado_el TEXT DEFAULT '', forma TEXT DEFAULT '', notas TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tarifas (
  id INTEGER PRIMARY KEY,
  servicio TEXT DEFAULT '', concepto TEXT NOT NULL, tipo TEXT DEFAULT 'proyecto',
  desde REAL DEFAULT 0, hasta REAL DEFAULT 0, moneda TEXT DEFAULT 'MXN', notas TEXT DEFAULT '', orden INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS costos (
  id INTEGER PRIMARY KEY,
  categoria TEXT DEFAULT 'fijo', concepto TEXT NOT NULL, proveedor TEXT DEFAULT '',
  monto REAL DEFAULT 0, moneda TEXT DEFAULT 'USD', frecuencia TEXT DEFAULT 'mensual', unidad TEXT DEFAULT '',
  tarifas TEXT DEFAULT '', notas TEXT DEFAULT '', orden INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS pagos (
  id INTEGER PRIMARY KEY,
  concepto TEXT NOT NULL, proveedor TEXT DEFAULT '', cliente TEXT DEFAULT '',
  monto REAL DEFAULT 0, moneda TEXT DEFAULT 'USD', frecuencia TEXT DEFAULT 'mensual', proximo TEXT DEFAULT '',
  cuenta TEXT DEFAULT '', forma TEXT DEFAULT '', automatico INTEGER DEFAULT 0, estado TEXT DEFAULT 'activo', notas TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pagos_hechos (
  id INTEGER PRIMARY KEY,
  pago_id INTEGER NOT NULL REFERENCES pagos(id) ON DELETE CASCADE,
  fecha TEXT NOT NULL, monto REAL DEFAULT 0, moneda TEXT DEFAULT 'USD', notas TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ajustes (clave TEXT PRIMARY KEY, valor TEXT DEFAULT '');
"""

# Columnas que se pueden escribir desde formularios o al importar (todo lo demás se ignora)
COLUMNAS = {
    "clientes": ["slug", "nombre", "contacto", "telefono", "correo", "ciudad", "idioma", "desde", "estado", "dominio",
                 "dominio_vence", "registrador", "repo", "servidor", "tipo_pagina", "panel_url", "notas"],
    "accesos": ["nombre", "url", "usuario", "donde", "dueno"],
    "servicios": ["servicio", "tipo", "precio", "moneda", "desde", "estado", "notas", "tarifa"],
    "tareas": ["texto", "hecho", "orden"],
    "trabajos": ["fecha", "descripcion", "tipo", "minutos", "cobrable"],
    "cobros": ["fecha", "concepto", "monto", "moneda", "pagado_el", "forma", "notas"],
    "tarifas": ["servicio", "concepto", "tipo", "desde", "hasta", "moneda", "notas", "orden"],
    # categoria: fijo (lo pagas aunque no haya clientes) · cliente (por cada cliente) · uso (por conversación, mensaje…)
    #            crecer (lo que tendrías que contratar para proyectos más grandes)
    # tarifas: conceptos de tarifas separados por ";" a los que se suma este costo (para el margen)
    # pagos: lo que el estudio paga (servidor, dominios, IA…), con su próximo vencimiento.
    #   cliente: slug del cliente si el pago es por él (ej. su dominio) · cuenta: dónde se paga (URL o "GoDaddy, cuenta de …")
    "pagos": ["concepto", "proveedor", "cliente", "monto", "moneda", "frecuencia", "proximo", "cuenta", "forma", "automatico", "estado", "notas"],
    "pagos_hechos": ["fecha", "monto", "moneda", "notas"],
    "costos": ["categoria", "concepto", "proveedor", "monto", "moneda", "frecuencia", "unidad", "tarifas", "notas", "orden"],
}


class DB:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self.conn() as c:
            c.executescript(ESQUEMA)
            # Bases creadas antes de que existiera la columna (la tarifa se liga por su concepto, no por id,
            # porque al importar las tarifas se vuelven a crear)
            cols = {r[1] for r in c.execute("PRAGMA table_info(servicios)")}
            if "tarifa" not in cols:
                c.execute("ALTER TABLE servicios ADD COLUMN tarifa TEXT DEFAULT ''")

    def conn(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        return c

    def all(self, sql, p=()):
        with self.conn() as c:
            return [dict(r) for r in c.execute(sql, p).fetchall()]

    def one(self, sql, p=()):
        with self.conn() as c:
            r = c.execute(sql, p).fetchone()
            return dict(r) if r else None

    def run(self, sql, p=()):
        with self._lock, self.conn() as c:
            cur = c.execute(sql, p)
            return cur.lastrowid

    def insert(self, tabla, datos: dict, **extra):
        cols = [k for k in COLUMNAS[tabla] if k in datos] + list(extra)
        vals = [datos[k] for k in COLUMNAS[tabla] if k in datos] + list(extra.values())
        return self.run(f"INSERT INTO {tabla} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", vals)

    def update(self, tabla, rid, datos: dict):
        cols = [k for k in COLUMNAS[tabla] if k in datos]
        if cols:
            self.run(f"UPDATE {tabla} SET {','.join(c + '=?' for c in cols)} WHERE id=?", [datos[k] for k in cols] + [rid])

    def delete(self, tabla, rid):
        assert tabla in COLUMNAS
        self.run(f"DELETE FROM {tabla} WHERE id=?", (rid,))
