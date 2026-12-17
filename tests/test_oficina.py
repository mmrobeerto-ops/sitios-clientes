import json

import pytest
from fastapi.testclient import TestClient

from oficina import md
from oficina.main import create_app

H = {"origin": "http://testserver"}


@pytest.fixture
def ofi(tmp_path, monkeypatch):
    monkeypatch.setenv("OFICINA_USER", "martin")
    monkeypatch.setenv("OFICINA_PASSWORD", "clave-de-prueba")
    monkeypatch.setenv("OFICINA_SECRET", "secreto-de-prueba")
    app = create_app(str(tmp_path / "o.db"))
    with TestClient(app) as c:
        c.app_ = app
        yield c


def entrar(c, clave="clave-de-prueba"):
    return c.post("/login", data={"usuario": "Martin", "clave": clave}, headers=H, follow_redirects=False)


def test_sin_sesion_manda_al_login(ofi):
    r = ofi.get("/", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"
    assert ofi.post("/clientes", data={"nombre": "x", "slug": "x"}, headers=H).status_code == 401
    assert ofi.get("/exportar", follow_redirects=False).status_code == 303


def test_login_malo_y_bueno(ofi):
    r = entrar(ofi, "mala")
    assert "incorrectos" in r.headers["location"]
    r = entrar(ofi)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert "samesite=strict" in r.headers["set-cookie"].lower() and "httponly" in r.headers["set-cookie"].lower()
    r = ofi.get("/")
    assert r.status_code == 200 and "Clientes activos" in r.text and r.headers["x-robots-tag"].startswith("noindex")


def test_demasiados_intentos(ofi):
    for _ in range(6):
        entrar(ofi, "mala")
    assert "Demasiados" in entrar(ofi).headers["location"]


def test_rechaza_formularios_de_otro_sitio(ofi):
    entrar(ofi)
    r = ofi.post("/clientes", data={"nombre": "X", "slug": "x"}, headers={"origin": "https://malo.example"})
    assert r.status_code == 403


def test_cliente_servicio_checklist_trabajo_y_cobro(ofi):
    entrar(ofi)
    r = ofi.post("/clientes", data={"nombre": "Big's <Lawn>", "slug": "bigs", "estado": "activo", "dominio": "https://bigslawn.com/"}, headers=H)
    assert r.status_code == 200 and "Big&#x27;s &lt;Lawn&gt;" in r.text and "<Lawn>" not in r.text   # se escapa
    db = ofi.app_.state.db
    assert db.one("SELECT dominio FROM clientes")["dominio"] == "bigslawn.com"
    # Servicio con su checklist sacado de la guía
    ofi.post("/clientes/bigs/servicios", data={"servicio": "web", "precio": "12000", "moneda": "MXN", "estado": "entregado", "checklist": "1"}, headers=H)
    ofi.post("/clientes/bigs/servicios", data={"servicio": "alojamiento", "precio": "600", "moneda": "MXN", "estado": "activo"}, headers=H)
    tareas = db.all("SELECT * FROM tareas")
    assert len(tareas) >= 8 and any("Diagnóstico" in t["texto"] for t in tareas)
    ofi.post(f"/tareas/{tareas[0]['id']}/marcar", headers=H)
    assert db.one("SELECT hecho FROM tareas WHERE id=?", (tareas[0]["id"],))["hecho"] == 1
    # Bitácora y cobros
    ofi.post("/clientes/bigs/trabajos", data={"fecha": "2026-12-01", "descripcion": "Cambié precios", "tipo": "Cambio menor", "minutos": "20"}, headers=H)
    ofi.post("/clientes/bigs/cobros", data={"fecha": "2026-12-01", "concepto": "Página, anticipo", "monto": "6000", "moneda": "MXN"}, headers=H)
    ofi.post("/clientes/bigs/cobrar-mes", headers=H)
    ofi.post("/clientes/bigs/cobrar-mes", headers=H)          # no duplica
    assert db.one("SELECT COUNT(*) n FROM cobros")["n"] == 2
    ficha = ofi.get("/clientes/bigs").text
    assert "Cambié precios" in ficha and "$6,600 MXN" in ficha and "$600 MXN" in ficha
    b = db.one("SELECT id FROM cobros WHERE concepto LIKE 'Página%'")
    ofi.post(f"/cobros/{b['id']}/pagado", data={"forma": "Transferencia"}, headers=H)
    assert "$600 MXN" in ofi.get("/cobros").text
    assert "Cobrado este mes" in ofi.get("/").text


def test_accesos_no_tiene_campo_de_contrasena(ofi):
    entrar(ofi)
    ofi.post("/clientes", data={"nombre": "DiDi", "slug": "didi"}, headers=H)
    ficha = ofi.get("/clientes/didi").text
    assert 'type="password"' not in ficha and "Bitwarden" in ficha


def test_exportar_e_importar(ofi, tmp_path, monkeypatch):
    entrar(ofi)
    datos = {"tarifas": [{"concepto": "Sitio de 4 a 6 secciones", "tipo": "proyecto", "desde": 8000, "hasta": 15000, "moneda": "MXN"}],
             "clientes": [{"slug": "didi", "nombre": "Aliado Zona Este", "estado": "activo", "dominio": "didialiadotijuana.com",
                           "servicios": [{"servicio": "agente", "tipo": "proyecto", "estado": "entregado", "precio": 0, "moneda": "MXN",
                                          "tareas": [{"texto": "Probar 20 conversaciones", "hecho": 1}]}],
                           "trabajos": [{"fecha": "2026-12-03", "descripcion": "Página nueva", "tipo": "Proyecto"}]}]}
    r = ofi.post("/importar", data={"datos": json.dumps(datos)}, headers=H)
    assert r.status_code == 200 and "Importado" in r.text
    ofi.post("/importar", data={"datos": json.dumps(datos)}, headers=H)     # dos veces no duplica
    db = ofi.app_.state.db
    assert db.one("SELECT COUNT(*) n FROM trabajos")["n"] == 1 and db.one("SELECT COUNT(*) n FROM servicios")["n"] == 1
    assert db.one("SELECT COUNT(*) n FROM tarifas")["n"] == 1
    assert "$8,000 MXN" in ofi.get("/tarifas").text
    out = ofi.get("/exportar").json()
    assert out["clientes"][0]["servicios"][0]["tareas"][0]["texto"] == "Probar 20 conversaciones"
    # El respaldo se puede cargar en un panel vacío
    monkeypatch.setenv("OFICINA_PASSWORD", "clave-de-prueba")
    with TestClient(create_app(str(tmp_path / "otra.db"))) as c2:
        entrar(c2)
        c2.post("/importar", data={"datos": json.dumps(out)}, headers=H)
        assert "Aliado Zona Este" in c2.get("/clientes").text
    r = ofi.post("/importar", data={"datos": "no es json"}, headers=H)
    assert r.status_code == 200 and "No se importó nada" in r.text


def test_importar_archivo_y_texto_del_celular(ofi):
    entrar(ofi)
    datos = {"clientes": [{"slug": "bigs", "nombre": "BIG'S"}]}
    r = ofi.post("/importar", files={"archivo": ("respaldo.json", json.dumps(datos).encode("utf-8-sig"), "application/json")}, headers=H)
    assert "Importado" in r.text and "BIG" in ofi.get("/clientes").text
    # Pegado desde el celular: comillas tipográficas y texto alrededor
    pegado = 'Aquí va:\n' + json.dumps({"clientes": [{"slug": "didi", "nombre": "DiDi"}]}).replace('"', "\u201c") + "\nfin"
    assert "Importado" in ofi.post("/importar", data={"datos": pegado}, headers=H).text
    assert "DiDi" in ofi.get("/clientes").text


def test_borrar_cliente_pide_confirmar(ofi):
    entrar(ofi)
    ofi.post("/clientes", data={"nombre": "Prueba", "slug": "prueba"}, headers=H)
    assert ofi.post("/clientes/prueba/borrar", data={"confirmar": "otra"}, headers=H).status_code == 400
    ofi.post("/clientes/prueba/borrar", data={"confirmar": "prueba"}, headers=H)
    assert ofi.get("/clientes/prueba").status_code == 404


def test_guias_se_ven_y_no_salen_de_operacion(ofi):
    entrar(ofi)
    r = ofi.get("/guias/FALLAS")
    assert r.status_code == 200 and "diagnostico.sh" in r.text and "<pre><code>" in r.text
    assert ofi.get("/guias/servicios").status_code == 200
    assert "Antes de entregar" in ofi.get("/guias/servicios/pagina-web").text
    assert ofi.get("/guias/../CLAUDE").status_code == 404
    assert ofi.get("/guias/..%2F..%2Fetc%2Fpasswd").status_code == 404


def test_markdown_escapa_html():
    out = md.render("Hola <script>alert(1)</script> **bien** [x](javascript:alert(1))")
    assert "<script>" not in out and "<b>bien</b>" in out and "javascript:" not in out


def test_valor_segun_tarifas(ofi):
    from datetime import date
    from oficina.main import meses_desde
    assert meses_desde("2026-11-26", date(2026, 12, 5)) == 1
    assert meses_desde("2026-11-26", date(2026, 12, 26)) == 2
    assert meses_desde("2027-01-01", date(2026, 12, 5)) == 0
    entrar(ofi)
    datos = {"tarifas": [{"concepto": "Sitio", "tipo": "proyecto", "desde": 8000, "hasta": 15000, "moneda": "MXN"},
                         {"concepto": "Presencia", "tipo": "mensual", "desde": 500, "hasta": 900, "moneda": "MXN"}],
             "clientes": [{"slug": "didi", "nombre": "Aliado", "servicios": [
                 {"servicio": "web", "tipo": "proyecto", "estado": "entregado", "tarifa": "Sitio"},
                 {"servicio": "alojamiento", "tipo": "mensual", "estado": "activo", "desde": date.today().isoformat(), "tarifa": "Presencia"},
                 {"servicio": "otro", "tipo": "proyecto", "estado": "entregado"}],
                 "cobros": [{"fecha": "2026-12-01", "concepto": "Página web · anticipo 50 %", "monto": 4000, "moneda": "MXN", "pagado_el": "2026-12-01"}]}]}
    ofi.post("/importar", data={"datos": json.dumps(datos)}, headers=H)
    ficha = ofi.get("/clientes/didi").text
    assert "$8,500 MXN – $15,900 MXN" in ficha          # sitio + 1 mes de alojamiento
    assert "Falta al menos $4,500 MXN" in ficha and "sin tarifa ligada" in ficha
    # Desglose: anticipo y entrega del sitio (4,000–7,500 c/u) y la mensualidad del mes
    assert "Página web · anticipo 50 %" in ficha and "Página web · entrega 50 %" in ficha
    assert "$4,000 MXN – $7,500 MXN" in ficha and "Mensualidad " + date.today().isoformat()[:7] + " · Alojamiento con TZANIX" in ficha
    cobros = ofi.get("/cobros").text
    assert "$4,500 MXN" in cobros and "Desglose por cliente" in cobros
    # Registrar los pagos que faltan: con el mínimo de la tarifa, sin duplicar
    ofi.post("/clientes/didi/cobros-tarifa", headers=H)
    ofi.post("/clientes/didi/cobros-tarifa", headers=H)
    db = ofi.app_.state.db
    filas = {b["concepto"]: b for b in db.all("SELECT * FROM cobros")}
    assert filas["Página web · entrega 50 %"]["monto"] == 4000 and len(filas) == 5   # anticipo ya pagado + entrega + mes + anticipo/entrega de "otro"
    assert filas["Otro · entrega 50 %"]["monto"] == 0 and "Sin precio" in filas["Otro · entrega 50 %"]["notas"]
    assert "Mínimo de la tarifa" in filas["Página web · entrega 50 %"]["notas"]
    rid = filas["Página web · entrega 50 %"]["id"]
    ofi.post(f"/cobros/{rid}/monto", data={"monto": "6000", "moneda": "MXN"}, headers=H)
    assert db.one("SELECT monto FROM cobros WHERE id=?", (rid,))["monto"] == 6000
    assert ofi.get("/exportar").json()["clientes"][0]["servicios"][0]["tarifa"] == "Sitio"


def test_migra_base_sin_columna_tarifa(tmp_path, monkeypatch):
    import sqlite3
    p = tmp_path / "vieja.db"
    with sqlite3.connect(p) as c:
        c.execute("CREATE TABLE servicios (id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL, servicio TEXT NOT NULL, tipo TEXT NOT NULL DEFAULT 'mensual', "
                  "precio REAL DEFAULT 0, moneda TEXT DEFAULT 'MXN', desde TEXT DEFAULT '', estado TEXT DEFAULT 'activo', notas TEXT DEFAULT '')")
    from oficina.db import DB
    DB(str(p))
    with sqlite3.connect(p) as c:
        assert "tarifa" in {r[1] for r in c.execute("PRAGMA table_info(servicios)")}


def test_importar_desde_la_terminal(tmp_path, monkeypatch, capsys):
    import base64, gzip, io
    from oficina import importar
    datos = {"clientes": [{"slug": "bigs", "nombre": "BIG'S"}]}
    linea = base64.b64encode(gzip.compress(json.dumps(datos).encode())).decode()
    monkeypatch.setattr("sys.stdin", io.StringIO(linea + "\n"))
    importar.main([str(tmp_path / "t.db")])
    assert "IMPORTADO" in capsys.readouterr().out
    from oficina.db import DB
    assert DB(str(tmp_path / "t.db")).one("SELECT nombre FROM clientes")["nombre"] == "BIG'S"
    with pytest.raises(SystemExit):
        importar.leer("esto no sirve")


def test_servicio_incluido_no_se_cobra_doble(ofi):
    from datetime import date
    entrar(ofi)
    hoy_ = date.today().isoformat()
    datos = {"tarifas": [{"concepto": "Crecimiento", "tipo": "mensual", "desde": 3000, "hasta": 5000, "moneda": "MXN"}],
             "clientes": [{"slug": "bigs", "nombre": "BIG'S", "servicios": [
                 {"servicio": "publicidad", "tipo": "mensual", "estado": "activo", "desde": hoy_, "tarifa": "Crecimiento"},
                 {"servicio": "alojamiento", "tipo": "mensual", "estado": "incluido", "desde": hoy_}]}]}
    ofi.post("/importar", data={"datos": json.dumps(datos)}, headers=H)
    ficha = ofi.get("/clientes/bigs").text
    assert "$3,000 MXN – $5,000 MXN" in ficha and "sin tarifa ligada: no entran" not in ofi.get("/cobros").text
    assert "Mensualidad " + hoy_[:7] + " · Alojamiento" not in ficha


def test_importar_actualiza_cobro_pendiente_sin_duplicar(tmp_path):
    from oficina.db import DB
    app = create_app(str(tmp_path / "c.db"))
    cobro = {"fecha": "2026-11-26", "concepto": "Mensualidad 2026-11 · Manejo de publicidad", "monto": 199, "moneda": "USD"}
    app.state.importar({"clientes": [{"slug": "bigs", "nombre": "BIG'S", "cobros": [cobro]}]})
    app.state.importar({"clientes": [{"slug": "bigs", "nombre": "BIG'S", "cobros": [{**cobro, "fecha": "2026-11-30", "monto": 249}]}]})
    db = DB(str(tmp_path / "c.db"))
    filas = db.all("SELECT fecha, monto FROM cobros")
    assert [(f["fecha"], f["monto"]) for f in filas] == [("2026-11-30", 249)]
    db.run("UPDATE cobros SET pagado_el='2026-12-01'")
    app.state.importar({"clientes": [{"slug": "bigs", "nombre": "BIG'S", "cobros": [{**cobro, "monto": 1}]}]})
    assert [f["monto"] for f in db.all("SELECT monto FROM cobros")] == [249]   # lo pagado no se toca


def test_importar_puede_quitar_cobros_pendientes(tmp_path):
    from oficina.db import DB
    app = create_app(str(tmp_path / "q.db"))
    a = {"fecha": "2026-11-30", "concepto": "Agente de IA · anticipo 50 %", "monto": 4950, "moneda": "MXN"}
    b = {"fecha": "2026-11-30", "concepto": "Mensualidad 2026-11 · Manejo de publicidad", "monto": 6500, "moneda": "MXN"}
    app.state.importar({"clientes": [{"slug": "d", "nombre": "D", "cobros": [a, b]}]})
    db = DB(str(tmp_path / "q.db"))
    db.run("UPDATE cobros SET pagado_el='2026-12-01' WHERE concepto LIKE 'Mensualidad%'")
    app.state.importar({"clientes": [{"slug": "d", "nombre": "D", "cobros": [
        {"concepto": a["concepto"], "quitar": True}, {"concepto": b["concepto"], "quitar": True}]}]})
    assert [f["concepto"] for f in db.all("SELECT concepto FROM cobros")] == [b["concepto"]]   # lo pagado se queda


def test_costos_margen_y_calculadora(ofi):
    entrar(ofi)
    datos = {"ajustes": {"tipo_cambio": 20, "valor_hora": 100},
             "tarifas": [{"concepto": "Presencia", "tipo": "mensual", "desde": 700, "moneda": "MXN"},
                         {"concepto": "Sitio", "tipo": "proyecto", "desde": 10000, "moneda": "MXN"}],
             "costos": [{"categoria": "fijo", "concepto": "Servidor", "monto": 12, "moneda": "USD", "frecuencia": "mensual"},
                        {"categoria": "fijo", "concepto": "Dominio propio", "monto": 600, "moneda": "MXN", "frecuencia": "anual"},
                        {"categoria": "cliente", "concepto": "Espacio en el servidor", "monto": 1.5, "moneda": "USD",
                         "frecuencia": "mensual", "tarifas": "Presencia"},
                        {"categoria": "tiempo", "concepto": "Cambios del mes", "monto": 1, "frecuencia": "horas al mes", "tarifas": "Presencia"},
                        {"categoria": "tiempo", "concepto": "Hacer el sitio", "monto": 20, "frecuencia": "horas (único)", "tarifas": "Sitio"},
                        {"categoria": "uso", "concepto": "IA por conversación", "monto": 0.1, "moneda": "USD",
                         "frecuencia": "por uso", "unidad": "conversación"}]}
    ofi.post("/importar", data={"datos": json.dumps(datos)}, headers=H)
    ofi.post("/importar", data={"datos": json.dumps(datos)}, headers=H)   # reemplaza, no duplica
    db = ofi.app_.state.db
    assert db.one("SELECT COUNT(*) n FROM costos")["n"] == 6
    r = ofi.get("/costos")
    assert r.status_code == 200
    assert "$290 MXN" in r.text            # fijos: 12 USD × 20 + 600/12
    assert "$130 MXN/mes" in r.text        # Presencia: 1.5 × 20 + 1 h × 100
    assert "81 %" in r.text                # (700 − 130) / 700
    assert "$2,000 MXN" in r.text and "80 %" in r.text   # Sitio: 20 h × 100
    cid = db.one("SELECT id FROM costos WHERE concepto='IA por conversación'")["id"]
    assert "$600 MXN" in ofi.get(f"/costos?u{cid}=300").text   # 300 × 0.1 × 20
    ofi.post("/costos/ajustes", data={"tipo_cambio": "18", "valor_hora": "100"}, headers=H)
    assert "$266 MXN" in ofi.get("/costos").text   # 12 × 18 + 50
    ofi.post("/costos", data={"concepto": "Canva", "categoria": "crecer", "monto": "120", "moneda": "USD", "frecuencia": "anual"}, headers=H)
    assert "Canva" in ofi.get("/costos").text and "$266 MXN" in ofi.get("/costos").text   # "para crecer" no suma a los fijos
    out = ofi.get("/exportar").json()
    assert len(out["costos"]) == 7 and float(out["ajustes"]["tipo_cambio"]) == 18


def test_pagos_vencimientos_historial_y_respaldo(ofi):
    from datetime import date, timedelta
    entrar(ofi)
    db = ofi.app_.state.db
    ayer = (date.today() - timedelta(days=1)).isoformat()
    en5 = (date.today() + timedelta(days=5)).isoformat()
    ofi.post("/clientes", data={"nombre": "Big's", "slug": "bigs", "dominio": "bigslawn.com", "dominio_vence": en5, "registrador": "GoDaddy"}, headers=H)
    cid = db.one("SELECT id FROM clientes WHERE slug='bigs'")["id"]
    db.insert("servicios", {"servicio": "agente", "tipo": "proyecto", "estado": "en construcción"}, cliente_id=cid)
    ofi.post("/pagos", data={"concepto": "Servidor sitios-sfo", "proveedor": "DigitalOcean", "monto": "24", "moneda": "USD",
                             "frecuencia": "mensual", "proximo": ayer, "cuenta": "https://cloud.digitalocean.com/account/billing"}, headers=H)
    r = ofi.get("/pagos")
    assert r.status_code == 200 and "vencido hace 1 d" in r.text and "Pagar aquí" in r.text
    assert "Servidores y dominios" in r.text
    # Sugerencias: el dominio del cliente y los pagos de su agente de IA
    assert "Dominios de clientes sin anotar" in r.text and "bigslawn.com" in r.text
    assert "IA del agente de Big&#x27;s" in r.text and "WhatsApp del agente de Big&#x27;s" in r.text
    assert "Servidor sitios-sfo" in ofi.get("/").text   # aviso en Inicio
    # Ya lo pagué: historial + próxima fecha un mes después
    pid = db.one("SELECT id FROM pagos")["id"]
    ofi.post(f"/pagos/{pid}/pagado", headers=H)
    pg = db.one("SELECT * FROM pagos WHERE id=?", (pid,))
    assert pg["proximo"] > date.today().isoformat()
    assert db.one("SELECT COUNT(*) n FROM pagos_hechos")["n"] == 1
    # Dominio del cliente: al pagarlo se mueve también la fecha de su ficha
    ofi.post("/pagos", data={"concepto": "Dominio bigslawn.com", "cliente": "bigs", "proveedor": "GoDaddy", "monto": "22",
                             "frecuencia": "anual", "proximo": en5}, headers=H)
    did = db.one("SELECT id FROM pagos WHERE cliente='bigs'")["id"]
    ofi.post(f"/pagos/{did}/pagado", headers=H)
    assert db.one("SELECT dominio_vence FROM clientes WHERE slug='bigs'")["dominio_vence"][:4] == str(date.fromisoformat(en5).year + 1)
    r = ofi.get("/pagos")
    assert "Dominios de clientes sin anotar" not in r.text and "Agentes de IA sin pago anotado" in r.text
    # Respaldo: exporta e importa sin duplicar
    out = ofi.get("/exportar").json()
    assert len(out["pagos"]) == 2 and len(out["pagos"][0]["hechos"]) == 1
    ofi.post("/importar", data={"datos": json.dumps(out)}, headers=H)
    assert db.one("SELECT COUNT(*) n FROM pagos")["n"] == 2 and db.one("SELECT COUNT(*) n FROM pagos_hechos")["n"] == 2
