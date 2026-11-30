#!/usr/bin/env bash
# =============================================================================
# Crea en GitHub: etiquetas, historias de usuario e Issues de TaskManager-DevOps,
# y un tablero de GitHub Projects con los campos que pide la actividad.
#
# Requisitos:  GitHub CLI (https://cli.github.com) con sesión iniciada:
#     gh auth login
#     gh auth refresh -s project      # permiso para crear el tablero
#
# Uso (dentro de la carpeta del repositorio):
#     bash scripts/setup_github.sh  USUARIO_DUEÑO  INTEGRANTE1 INTEGRANTE2 INTEGRANTE3
# Ejemplo:
#     bash scripts/setup_github.sh  ana-dev  ana-dev luis-gh maria-code
# =============================================================================
set -euo pipefail

OWNER="${1:?Indica el usuario dueño del repositorio}"
I1="${2:-$OWNER}"; I2="${3:-$OWNER}"; I3="${4:-$OWNER}"
REPO="$OWNER/TaskManager-DevOps"

echo "==> Etiquetas"
label() { gh label create "$1" --color "$2" --description "$3" -R "$REPO" --force >/dev/null; }
label "historia-usuario" "1d76db" "Historia de usuario"
label "plan"     "c5def5" "Fase DevOps: Plan"
label "code"     "0e8a16" "Fase DevOps: Code"
label "build"    "bfdadc" "Fase DevOps: Build"
label "test"     "fbca04" "Fase DevOps: Test"
label "release"  "5319e7" "Fase DevOps: Release"
label "deploy"   "b60205" "Fase DevOps: Deploy"
label "operate"  "006b75" "Fase DevOps: Operate"
label "monitor"  "0052cc" "Fase DevOps: Monitor"
label "bug"      "d73a4a" "Error encontrado en pruebas"
label "incidencia" "e99695" "Incidencia detectada en producción"
label "mejora"   "a2eeef" "Propuesta para v2"

issue() { # titulo  asignado  etiquetas  cuerpo
  gh issue create -R "$REPO" --title "$1" --assignee "$2" --label "$3" --body "$4" | tail -1
}

echo "==> Historias de usuario"
issue "HU1: Registrar tareas" "$I1" "historia-usuario,code" "Como usuario del sistema, quiero registrar nuevas tareas para organizar mis actividades.

**Criterios de aceptación**
- [ ] Permite ingresar el nombre de la tarea.
- [ ] Permite agregar una descripción.
- [ ] Permite seleccionar una prioridad.
- [ ] Guarda la tarea.
- [ ] Muestra un mensaje de confirmación.
- [ ] Si el nombre está vacío, muestra una validación."

issue "HU2: Cambiar estado de tareas" "$I2" "historia-usuario,code" "Como usuario, quiero cambiar el estado de una tarea para conocer su progreso.

**Criterios de aceptación**
- [ ] Permite seleccionar Pendiente.
- [ ] Permite seleccionar En proceso.
- [ ] Permite seleccionar Terminada.
- [ ] El cambio se refleja en el listado de tareas."

issue "HU3: Consultar tareas" "$I1" "historia-usuario,code" "Como usuario, quiero ver todas las tareas registradas para identificar las pendientes y las terminadas.

**Criterios de aceptación**
- [ ] Muestra el listado con nombre, descripción, prioridad y estado.
- [ ] Ordena las tareas por prioridad (Alta primero).
- [ ] Permite filtrar por estado y por prioridad.
- [ ] Muestra un contador de tareas por estado.
- [ ] Muestra un mensaje cuando no hay tareas."

issue "HU4: Editar tareas" "$I2" "historia-usuario,code" "Como usuario, quiero modificar la información de una tarea para corregir o actualizar sus datos.

**Criterios de aceptación**
- [ ] Al seleccionar Editar, el formulario se llena con los datos actuales.
- [ ] Permite cambiar nombre, descripción, prioridad y estado.
- [ ] No permite guardar con el nombre vacío.
- [ ] Muestra un mensaje de confirmación y actualiza el listado.
- [ ] Permite cancelar la edición."

issue "HU5: Eliminar tareas" "$I3" "historia-usuario,code" "Como usuario, quiero eliminar tareas que ya no son necesarias para evitar duplicidad.

**Criterios de aceptación**
- [ ] Cada tarea tiene un botón Eliminar.
- [ ] Pide confirmación antes de eliminar.
- [ ] La tarea desaparece del listado.
- [ ] Muestra un mensaje de confirmación."

issue "HU6: Asignar prioridad" "$I3" "historia-usuario,code" "Como usuario, quiero clasificar las tareas como Alta, Media o Baja para atender primero las más importantes.

**Criterios de aceptación**
- [ ] Permite elegir Alta, Media o Baja al registrar y al editar.
- [ ] La prioridad por defecto es Media.
- [ ] La prioridad se distingue visualmente (color) en el listado.
- [ ] Rechaza valores de prioridad no válidos."

echo "==> Issues de trabajo"
issue "Crear la estructura inicial del proyecto" "$I1" "plan" "Crear app.py, requirements.txt, templates/, static/ y tests/ según la estructura de la actividad."
issue "Diseñar la interfaz del sistema" "$I2" "code" "Formulario de registro/edición, listado de tareas, filtros y estilos (index.html, style.css)."
issue "Implementar el registro de tareas (RF01)" "$I1" "code" "Endpoint POST /api/tasks con validación de nombre obligatorio. Rama: feature/registro-tareas"
issue "Implementar la consulta de tareas (RF02)" "$I1" "code" "Endpoint GET /api/tasks con filtros y listado en la interfaz."
issue "Implementar la edición de tareas (RF03)" "$I2" "code" "Endpoint PUT /api/tasks/<id> y formulario de edición. Rama: feature/editar-tareas"
issue "Implementar la eliminación de tareas (RF04)" "$I3" "code" "Endpoint DELETE /api/tasks/<id> con confirmación. Rama: feature/eliminar-tareas"
issue "Implementar el cambio de estado (RF05)" "$I2" "code" "Endpoint PATCH /api/tasks/<id>/estado y selector en el listado."
issue "Implementar la asignación de prioridad (RF06)" "$I3" "code" "Validación de prioridad y estilos por prioridad."
issue "Implementar las pruebas unitarias" "$I3" "test" "Pruebas con pytest para CP01–CP07 en tests/test_app.py."
issue "Configurar integración continua (ci.yml)" "$I3" "build" "Workflow de GitHub Actions que instala dependencias y ejecuta pytest en cada push y PR."
issue "Ejecutar la matriz de pruebas funcionales" "$I1" "test" "Ejecutar manualmente CP01–CP07 y registrar resultados."
issue "Publicar Release v1.0.0 y workflow de entrega" "$I2" "release" "Crear cd.yml y publicar el Release v1.0.0."
issue "Desplegar la aplicación en Render" "$I3" "deploy" "Conectar el repositorio en Render, configurar build/start y verificar la URL pública."
issue "Configurar el monitoreo de la aplicación" "$I1" "monitor" "Endpoint /health y workflow monitor.yml con la variable APP_URL."
issue "Documento de resultados y conclusiones" "$I2" "plan" "Integrar evidencias, respuestas a las preguntas de análisis y conclusiones."

echo "==> Tablero de GitHub Projects"
PROJECT_NUM=$(gh project create --owner "$OWNER" --title "TaskManager-DevOps" --format json --jq '.number')
echo "Proyecto #$PROJECT_NUM creado"
gh project link "$PROJECT_NUM" --owner "$OWNER" --repo "$REPO" >/dev/null || true

gh project field-create "$PROJECT_NUM" --owner "$OWNER" --name "Prioridad"   --data-type SINGLE_SELECT --single-select-options "Crítica,Alta,Media,Baja" >/dev/null
gh project field-create "$PROJECT_NUM" --owner "$OWNER" --name "Estimación"  --data-type NUMBER >/dev/null
gh project field-create "$PROJECT_NUM" --owner "$OWNER" --name "Fase DevOps" --data-type SINGLE_SELECT --single-select-options "Plan,Code,Build,Test,Release,Deploy,Operate,Monitor" >/dev/null
gh project field-create "$PROJECT_NUM" --owner "$OWNER" --name "Fecha límite" --data-type DATE >/dev/null

echo "==> Agregando los Issues al tablero"
for url in $(gh issue list -R "$REPO" --state all --limit 100 --json url --jq '.[].url'); do
  gh project item-add "$PROJECT_NUM" --owner "$OWNER" --url "$url" >/dev/null
done

cat <<EOF

Listo. Pasos manuales que faltan en el tablero (GitHub no permite hacerlos por CLI):
  1. Abre https://github.com/users/$OWNER/projects/$PROJECT_NUM
  2. Cambia la vista a "Board" (agrupada por Status).
  3. En el campo Status, deja las opciones: Backlog, To Do, In Progress, Review, Done.
  4. Llena Prioridad, Estimación, Fase DevOps y Fecha límite en cada tarjeta
     (los valores sugeridos están en el documento de resultados, tabla de Issues).
EOF
