"""TaskManager - Sistema web para la gestión de tareas (TechSolutions).

Backend en Flask con base de datos SQLite.
Expone una API REST (/api/tasks) consumida por el frontend (templates/index.html)
y un endpoint /health para monitoreo.
"""
import os
import sqlite3
import time
from datetime import datetime, timezone

from flask import Flask, g, jsonify, render_template, request

ESTADOS = ("Pendiente", "En proceso", "Terminada")
PRIORIDADES = ("Alta", "Media", "Baja")
APP_VERSION = "1.0.0"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(app.root_path, "taskmanager.db")
        ),
        START_TIME=time.time(),
    )
    if test_config:
        app.config.update(test_config)

    # ------------------------------------------------------------------ BD
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = sqlite3.connect(app.config["DATABASE"])
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS tareas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                descripcion TEXT DEFAULT '',
                prioridad TEXT NOT NULL DEFAULT 'Media',
                estado TEXT NOT NULL DEFAULT 'Pendiente',
                creada TEXT NOT NULL,
                actualizada TEXT NOT NULL
            )
            """
        )
        db.commit()
        db.close()

    init_db()
    app.init_db = init_db

    # ----------------------------------------------------------- helpers
    def ahora():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def to_dict(row):
        return {k: row[k] for k in row.keys()}

    def validar(data, parcial=False):
        """Devuelve (datos_limpios, error)."""
        if not isinstance(data, dict):
            return None, "El cuerpo de la petición debe ser JSON."
        limpio = {}
        if "nombre" in data or not parcial:
            nombre = str(data.get("nombre") or "").strip()
            if not nombre:
                return None, "El nombre de la tarea es obligatorio."
            if len(nombre) > 120:
                return None, "El nombre no puede exceder 120 caracteres."
            limpio["nombre"] = nombre
        if "descripcion" in data or not parcial:
            limpio["descripcion"] = str(data.get("descripcion") or "").strip()
        if "prioridad" in data or not parcial:
            # Normaliza la prioridad: acepta "alta", "ALTA", " Alta ", etc.
            prioridad = str(data.get("prioridad") or "Media").strip().capitalize()
            limpio["prioridad"] = prioridad
        if "estado" in data or not parcial:
            estado = data.get("estado") or "Pendiente"
            if estado not in ESTADOS:
                return None, f"Estado inválido. Use: {', '.join(ESTADOS)}."
            limpio["estado"] = estado
        return limpio, None

    def buscar(tarea_id):
        return get_db().execute(
            "SELECT * FROM tareas WHERE id = ?", (tarea_id,)
        ).fetchone()

    # ------------------------------------------------------------ vistas
    @app.route("/")
    def index():
        return render_template(
            "index.html", estados=ESTADOS, prioridades=PRIORIDADES, version=APP_VERSION
        )

    # RF02 - Consultar tareas (con filtros opcionales)
    @app.get("/api/tasks")
    def listar():
        sql = "SELECT * FROM tareas WHERE 1=1"
        params = []
        if request.args.get("estado"):
            sql += " AND estado = ?"
            params.append(request.args["estado"])
        if request.args.get("prioridad"):
            sql += " AND prioridad = ?"
            params.append(request.args["prioridad"])
        sql += (
            " ORDER BY CASE prioridad WHEN 'Alta' THEN 1 WHEN 'Media' THEN 2 ELSE 3 END,"
            " id DESC"
        )
        filas = get_db().execute(sql, params).fetchall()
        return jsonify([to_dict(f) for f in filas])

    @app.get("/api/tasks/<int:tarea_id>")
    def obtener(tarea_id):
        fila = buscar(tarea_id)
        if fila is None:
            return jsonify(error="Tarea no encontrada."), 404
        return jsonify(to_dict(fila))

    # RF01 - Registrar tareas (+ RF06 prioridad)
    @app.post("/api/tasks")
    def crear():
        datos, error = validar(request.get_json(silent=True))
        if error:
            return jsonify(error=error), 400
        t = ahora()
        db = get_db()
        cur = db.execute(
            "INSERT INTO tareas (nombre, descripcion, prioridad, estado, creada, actualizada)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (datos["nombre"], datos["descripcion"], datos["prioridad"], datos["estado"], t, t),
        )
        db.commit()
        tarea = to_dict(buscar(cur.lastrowid))
        return jsonify(mensaje="Tarea registrada correctamente.", tarea=tarea), 201

    # RF03 - Editar tareas
    @app.put("/api/tasks/<int:tarea_id>")
    def editar(tarea_id):
        if buscar(tarea_id) is None:
            return jsonify(error="Tarea no encontrada."), 404
        datos, error = validar(request.get_json(silent=True), parcial=True)
        if error:
            return jsonify(error=error), 400
        if not datos:
            return jsonify(error="No se enviaron campos para actualizar."), 400
        datos["actualizada"] = ahora()
        columnas = ", ".join(f"{k} = ?" for k in datos)
        db = get_db()
        db.execute(
            f"UPDATE tareas SET {columnas} WHERE id = ?", (*datos.values(), tarea_id)
        )
        db.commit()
        return jsonify(mensaje="Tarea actualizada.", tarea=to_dict(buscar(tarea_id)))

    # RF05 - Cambiar estado
    @app.patch("/api/tasks/<int:tarea_id>/estado")
    def cambiar_estado(tarea_id):
        if buscar(tarea_id) is None:
            return jsonify(error="Tarea no encontrada."), 404
        data = request.get_json(silent=True) or {}
        estado = data.get("estado")
        if estado not in ESTADOS:
            return jsonify(error=f"Estado inválido. Use: {', '.join(ESTADOS)}."), 400
        db = get_db()
        db.execute(
            "UPDATE tareas SET estado = ?, actualizada = ? WHERE id = ?",
            (estado, ahora(), tarea_id),
        )
        db.commit()
        return jsonify(mensaje="Estado actualizado.", tarea=to_dict(buscar(tarea_id)))

    # RF04 - Eliminar tareas
    @app.delete("/api/tasks/<int:tarea_id>")
    def eliminar(tarea_id):
        if buscar(tarea_id) is None:
            return jsonify(error="Tarea no encontrada."), 404
        db = get_db()
        db.execute("DELETE FROM tareas WHERE id = ?", (tarea_id,))
        db.commit()
        return jsonify(mensaje="Tarea eliminada.")

    # Estadísticas para el tablero
    @app.get("/api/stats")
    def stats():
        db = get_db()
        por_estado = {e: 0 for e in ESTADOS}
        for fila in db.execute("SELECT estado, COUNT(*) c FROM tareas GROUP BY estado"):
            por_estado[fila["estado"]] = fila["c"]
        return jsonify(total=sum(por_estado.values()), por_estado=por_estado)

    # Fase 7 - Monitoreo: disponibilidad, BD y tiempo de actividad
    @app.get("/health")
    def health():
        inicio = time.perf_counter()
        try:
            get_db().execute("SELECT 1").fetchone()
            bd = "ok"
        except sqlite3.Error as exc:  # pragma: no cover
            bd = f"error: {exc}"
        return jsonify(
            status="ok" if bd == "ok" else "degradado",
            database=bd,
            version=APP_VERSION,
            uptime_seconds=int(time.time() - app.config["START_TIME"]),
            db_check_ms=round((time.perf_counter() - inicio) * 1000, 2),
        ), (200 if bd == "ok" else 503)

    @app.after_request
    def registrar(resp):
        app.logger.info("%s %s -> %s", request.method, request.path, resp.status_code)
        return resp

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
"""TaskManager - Sistema web para la gestión de tareas (TechSolutions).

Backend en Flask con base de datos SQLite.
Expone una API REST (/api/tasks) consumida por el frontend (templates/index.html)
y un endpoint /health para monitoreo.
"""
import os
import sqlite3
import time
from datetime import datetime, timezone

from flask import Flask, g, jsonify, render_template, request

ESTADOS = ("Pendiente", "En proceso", "Terminada")
PRIORIDADES = ("Alta", "Media", "Baja")
APP_VERSION = "1.0.0"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(app.root_path, "taskmanager.db")
        ),
        START_TIME=time.time(),
    )
    if test_config:
        app.config.update(test_config)

    # ------------------------------------------------------------------ BD
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = sqlite3.connect(app.config["DATABASE"])
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS tareas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                descripcion TEXT DEFAULT '',
                prioridad TEXT NOT NULL DEFAULT 'Media',
                estado TEXT NOT NULL DEFAULT 'Pendiente',
                creada TEXT NOT NULL,
                actualizada TEXT NOT NULL
            )
            """
        )
        db.commit()
        db.close()

    init_db()
    app.init_db = init_db

    # ----------------------------------------------------------- helpers
    def ahora():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def to_dict(row):
        return {k: row[k] for k in row.keys()}

    def validar(data, parcial=False):
        """Devuelve (datos_limpios, error)."""
        if not isinstance(data, dict):
            return None, "El cuerpo de la petición debe ser JSON."
        limpio = {}
        if "nombre" in data or not parcial:
            nombre = str(data.get("nombre") or "").strip()
            if not nombre:
                return None, "El nombre de la tarea es obligatorio."
            if len(nombre) > 120:
                return None, "El nombre no puede exceder 120 caracteres."
            limpio["nombre"] = nombre
        if "descripcion" in data or not parcial:
            limpio["descripcion"] = str(data.get("descripcion") or "").strip()
        if "prioridad" in data or not parcial:
            prioridad = data.get("prioridad") or "Media"
            if prioridad not in PRIORIDADES:
                return None, f"Prioridad inválida. Use: {', '.join(PRIORIDADES)}."
            limpio["prioridad"] = prioridad
        if "estado" in data or not parcial:
            estado = data.get("estado") or "Pendiente"
            if estado not in ESTADOS:
                return None, f"Estado inválido. Use: {', '.join(ESTADOS)}."
            limpio["estado"] = estado
        return limpio, None

    def buscar(tarea_id):
        return get_db().execute(
            "SELECT * FROM tareas WHERE id = ?", (tarea_id,)
        ).fetchone()

    # ------------------------------------------------------------ vistas
    @app.route("/")
    def index():
        return render_template(
            "index.html", estados=ESTADOS, prioridades=PRIORIDADES, version=APP_VERSION
        )

    # RF02 - Consultar tareas (con filtros opcionales)
    @app.get("/api/tasks")
    def listar():
        sql = "SELECT * FROM tareas WHERE 1=1"
        params = []
        if request.args.get("estado"):
            sql += " AND estado = ?"
            params.append(request.args["estado"])
        if request.args.get("prioridad"):
            sql += " AND prioridad = ?"
            params.append(request.args["prioridad"])
        sql += (
            " ORDER BY CASE prioridad WHEN 'Alta' THEN 1 WHEN 'Media' THEN 2 ELSE 3 END,"
            " id DESC"
        )
        filas = get_db().execute(sql, params).fetchall()
        return jsonify([to_dict(f) for f in filas])

    @app.get("/api/tasks/<int:tarea_id>")
    def obtener(tarea_id):
        fila = buscar(tarea_id)
        if fila is None:
            return jsonify(error="Tarea no encontrada."), 404
        return jsonify(to_dict(fila))

    # RF01 - Registrar tareas (+ RF06 prioridad)
    @app.post("/api/tasks")
    def crear():
        datos, error = validar(request.get_json(silent=True))
        if error:
            return jsonify(error=error), 400
        t = ahora()
        db = get_db()
        cur = db.execute(
            "INSERT INTO tareas (nombre, descripcion, prioridad, estado, creada, actualizada)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (datos["nombre"], datos["descripcion"], datos["prioridad"], datos["estado"], t, t),
        )
        db.commit()
        tarea = to_dict(buscar(cur.lastrowid))
        return jsonify(mensaje="Tarea registrada correctamente.", tarea=tarea), 201

    # RF03 - Editar tareas
    @app.put("/api/tasks/<int:tarea_id>")
    def editar(tarea_id):
        if buscar(tarea_id) is None:
            return jsonify(error="Tarea no encontrada."), 404
        datos, error = validar(request.get_json(silent=True), parcial=True)
        if error:
            return jsonify(error=error), 400
        if not datos:
            return jsonify(error="No se enviaron campos para actualizar."), 400
        datos["actualizada"] = ahora()
        columnas = ", ".join(f"{k} = ?" for k in datos)
        db = get_db()
        db.execute(
            f"UPDATE tareas SET {columnas} WHERE id = ?", (*datos.values(), tarea_id)
        )
        db.commit()
        return jsonify(mensaje="Tarea actualizada.", tarea=to_dict(buscar(tarea_id)))

    # RF05 - Cambiar estado
    @app.patch("/api/tasks/<int:tarea_id>/estado")
    def cambiar_estado(tarea_id):
        if buscar(tarea_id) is None:
            return jsonify(error="Tarea no encontrada."), 404
        data = request.get_json(silent=True) or {}
        estado = data.get("estado")
        if estado not in ESTADOS:
            return jsonify(error=f"Estado inválido. Use: {', '.join(ESTADOS)}."), 400
        db = get_db()
        db.execute(
            "UPDATE tareas SET estado = ?, actualizada = ? WHERE id = ?",
            (estado, ahora(), tarea_id),
        )
        db.commit()
        return jsonify(mensaje="Estado actualizado.", tarea=to_dict(buscar(tarea_id)))

    # RF04 - Eliminar tareas
    @app.delete("/api/tasks/<int:tarea_id>")
    def eliminar(tarea_id):
        if buscar(tarea_id) is None:
            return jsonify(error="Tarea no encontrada."), 404
        db = get_db()
        db.execute("DELETE FROM tareas WHERE id = ?", (tarea_id,))
        db.commit()
        return jsonify(mensaje="Tarea eliminada.")

    # Estadísticas para el tablero
    @app.get("/api/stats")
    def stats():
        db = get_db()
        por_estado = {e: 0 for e in ESTADOS}
        for fila in db.execute("SELECT estado, COUNT(*) c FROM tareas GROUP BY estado"):
            por_estado[fila["estado"]] = fila["c"]
        return jsonify(total=sum(por_estado.values()), por_estado=por_estado)

    # Fase 7 - Monitoreo: disponibilidad, BD y tiempo de actividad
    @app.get("/health")
    def health():
        inicio = time.perf_counter()
        try:
            get_db().execute("SELECT 1").fetchone()
            bd = "ok"
        except sqlite3.Error as exc:  # pragma: no cover
            bd = f"error: {exc}"
        return jsonify(
            status="ok" if bd == "ok" else "degradado",
            database=bd,
            version=APP_VERSION,
            uptime_seconds=int(time.time() - app.config["START_TIME"]),
            db_check_ms=round((time.perf_counter() - inicio) * 1000, 2),
        ), (200 if bd == "ok" else 503)

    @app.after_request
    def registrar(resp):
        app.logger.info("%s %s -> %s", request.method, request.path, resp.status_code)
        return resp

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
