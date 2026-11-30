# TaskManager-DevOps

Sistema web para la gestión de tareas de **TechSolutions**, desarrollado aplicando las fases del ciclo DevOps con GitHub.

![CI](https://github.com/USUARIO/TaskManager-DevOps/actions/workflows/ci.yml/badge.svg)

## Funcionalidades

| Código | Funcionalidad | Dónde está |
|---|---|---|
| RF01 | Registrar tareas | `POST /api/tasks` |
| RF02 | Consultar tareas (con filtros por estado y prioridad) | `GET /api/tasks` |
| RF03 | Editar tareas | `PUT /api/tasks/<id>` |
| RF04 | Eliminar tareas | `DELETE /api/tasks/<id>` |
| RF05 | Cambiar estado (Pendiente / En proceso / Terminada) | `PATCH /api/tasks/<id>/estado` |
| RF06 | Asignar prioridad (Alta / Media / Baja) | campo `prioridad` |
| — | Monitoreo (disponibilidad, BD, uptime) | `GET /health` |

**Tecnologías:** Python 3.12 · Flask · SQLite · HTML/CSS/JavaScript · Pytest · GitHub Actions · Render.

## Estructura

```
TaskManager-DevOps/
├── app.py                  # Backend Flask + API REST + SQLite
├── requirements.txt
├── render.yaml / Procfile  # Despliegue
├── templates/index.html    # Interfaz
├── static/css/style.css
├── static/js/app.js
├── tests/test_app.py       # 26 pruebas unitarias (CP01–CP07)
├── scripts/setup_github.sh # Crea Issues, etiquetas y tablero
└── .github/workflows/
    ├── ci.yml              # Integración continua
    ├── cd.yml              # Entrega continua (al publicar un Release)
    └── monitor.yml         # Monitoreo programado
```

## Ejecutar localmente

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                   # http://localhost:5000
pytest -v                       # pruebas
```

---

## Guía paso a paso para el equipo

### Fase 1 · Plan
1. El dueño crea el repo **TaskManager-DevOps** (descripción: *Sistema web para la gestión de tareas*, con README) y agrega a los otros 2 integrantes en *Settings → Collaborators*.
2. Instalar [GitHub CLI](https://cli.github.com), luego:
   ```bash
   gh auth login
   gh auth refresh -s project
   bash scripts/setup_github.sh DUEÑO INTEGRANTE1 INTEGRANTE2 INTEGRANTE3
   ```
   Esto crea las 6 historias de usuario, 15 Issues, etiquetas por fase y el tablero con los campos *Prioridad, Estimación, Fase DevOps y Fecha límite*.
3. En el tablero: vista **Board**, columnas *Backlog, To Do, In Progress, Review, Done*. Captura de pantalla.

### Fase 2 · Code (ramas y Pull Requests)
Cada integrante sube su parte en su propia rama para que haya historial real:

| Integrante | Rama | Archivos que sube |
|---|---|---|
| 1 | `feature/estructura` y `feature/registro-tareas` | `app.py`, `requirements.txt`, `.gitignore`, `templates/` |
| 2 | `feature/interfaz-editar` | `static/css/`, `static/js/` |
| 3 | `feature/pruebas-ci` | `tests/`, `.github/workflows/ci.yml` |

```bash
git clone https://github.com/USUARIO/TaskManager-DevOps.git
cd TaskManager-DevOps
git checkout -b feature/registro-tareas
# copiar los archivos que te tocan
git add .
git commit -m "Agregar funcionalidad de registro de tareas (closes #1)"
git push origin feature/registro-tareas
```
En GitHub: **Pull requests → New pull request**, base `main`, describir cambios, pedir revisión a otro integrante, aprobar y hacer **Merge**. Escribir `closes #N` en el PR cierra el Issue automáticamente.

### Fase 3 · CI
Al hacer merge de `ci.yml`, revisar la pestaña **Actions**. Para la evidencia de "error detectado y corregido": en una rama, cambia temporalmente un `assert` (o rompe una validación), haz push, captura el ❌, corrígelo, push de nuevo y captura el ✅.

### Fase 4 · Test
Ejecutar la matriz CP01–CP07 en el navegador (ver documento de resultados). Si algo falla, crear un Issue con etiqueta `bug`, corregirlo en una rama `fix/...` y PR.

### Fase 5 · Release
**Releases → Create a new release** → tag `v1.0.0`, título *Primera versión estable de TaskManager*, notas con RF01–RF06 → **Publish**. El workflow `cd.yml` corre las pruebas y genera el artefacto descargable (pestaña Actions → la ejecución → *Artifacts*).

### Fase 6 · Deploy (Render, gratis)
1. Crear cuenta en [render.com](https://render.com) con GitHub.
2. **New → Web Service** → elegir `TaskManager-DevOps`.
3. Build command: `pip install -r requirements.txt` · Start command: `gunicorn app:app` · Plan: Free.
4. **Deploy**. Cada push a `main` vuelve a desplegar (*Auto-Deploy* = despliegue continuo).
5. Probar la URL pública: registrar, editar, cambiar estado y eliminar. Capturas.

> Nota: en el plan gratuito de Render el disco no es persistente; si el servicio se reinicia, la base SQLite vuelve a quedar vacía. Es una limitación conocida y se documenta como incidencia/mejora (migrar a PostgreSQL).

### Fase 7 · Operate & Monitor
- `https://TU-APP.onrender.com/health` muestra estado, BD, versión y uptime.
- En el repo: *Settings → Secrets and variables → Actions → Variables* → `APP_URL = https://TU-APP.onrender.com`.
- **Actions → Monitoreo → Run workflow**. Corre cada 6 h; si la app no responde, abre un Issue `incidencia` automáticamente.
- Logs de peticiones: panel *Logs* de Render.
