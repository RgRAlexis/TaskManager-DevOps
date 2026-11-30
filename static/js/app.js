// TaskManager - Frontend (consume la API REST /api/tasks)
const $ = (sel) => document.querySelector(sel);

const form = $("#task-form");
const lista = $("#task-list");
const campos = {
  id: $("#task-id"),
  nombre: $("#nombre"),
  descripcion: $("#descripcion"),
  prioridad: $("#prioridad"),
  estado: $("#estado"),
};

function toast(msg, error = false) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (error ? " error" : "");
  clearTimeout(t._timer);
  t._timer = setTimeout(() => (t.className = "toast"), 2600);
}

async function api(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.error || "Error inesperado");
  return data;
}

function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

// RF02 - Consultar
async function cargar() {
  const params = new URLSearchParams();
  if ($("#filtro-estado").value) params.set("estado", $("#filtro-estado").value);
  if ($("#filtro-prioridad").value) params.set("prioridad", $("#filtro-prioridad").value);

  const [tareas, stats] = await Promise.all([
    api("/api/tasks?" + params),
    api("/api/stats"),
  ]);

  $("#stats").innerHTML =
    `<span class="stat">Total <b>${stats.total}</b></span>` +
    window.ESTADOS
      .map((e) => `<span class="stat">${e} <b>${stats.por_estado[e] ?? 0}</b></span>`)
      .join("");

  $("#empty").hidden = tareas.length > 0;
  lista.innerHTML = tareas
    .map(
      (t) => `
    <li class="task p-${t.prioridad} ${t.estado === "Terminada" ? "done" : ""}" data-id="${t.id}">
      <div>
        <div class="task-name">${escapar(t.nombre)}</div>
        ${t.descripcion ? `<div class="task-desc">${escapar(t.descripcion)}</div>` : ""}
        <div class="meta">
          <span class="badge ${t.prioridad}">${t.prioridad}</span>
          <select class="estado-select" aria-label="Cambiar estado">
            ${window.ESTADOS.map(
              (e) => `<option ${e === t.estado ? "selected" : ""}>${e}</option>`
            ).join("")}
          </select>
        </div>
      </div>
      <div class="task-actions">
        <button class="ghost small btn-editar">Editar</button>
        <button class="danger small btn-eliminar">Eliminar</button>
      </div>
    </li>`
    )
    .join("");
}

function limpiarFormulario() {
  form.reset();
  campos.id.value = "";
  campos.prioridad.value = "Media";
  $("#form-title").textContent = "Nueva tarea";
  $("#btn-guardar").textContent = "Guardar tarea";
  $("#btn-cancelar").hidden = true;
  campos.nombre.classList.remove("invalid");
  $("#nombre-error").hidden = true;
}

// RF01 / RF03 - Registrar o editar
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const nombre = campos.nombre.value.trim();
  if (!nombre) {
    campos.nombre.classList.add("invalid");
    $("#nombre-error").hidden = false;
    campos.nombre.focus();
    return;
  }
  const payload = {
    nombre,
    descripcion: campos.descripcion.value.trim(),
    prioridad: campos.prioridad.value,
    estado: campos.estado.value,
  };
  try {
    const id = campos.id.value;
    const data = id
      ? await api(`/api/tasks/${id}`, { method: "PUT", body: JSON.stringify(payload) })
      : await api("/api/tasks", { method: "POST", body: JSON.stringify(payload) });
    toast(data.mensaje);
    limpiarFormulario();
    cargar();
  } catch (err) {
    toast(err.message, true);
  }
});

$("#btn-cancelar").addEventListener("click", limpiarFormulario);
campos.nombre.addEventListener("input", () => {
  campos.nombre.classList.remove("invalid");
  $("#nombre-error").hidden = true;
});

lista.addEventListener("click", async (e) => {
  const li = e.target.closest(".task");
  if (!li) return;
  const id = li.dataset.id;

  if (e.target.classList.contains("btn-editar")) {
    const t = await api(`/api/tasks/${id}`);
    campos.id.value = t.id;
    campos.nombre.value = t.nombre;
    campos.descripcion.value = t.descripcion;
    campos.prioridad.value = t.prioridad;
    campos.estado.value = t.estado;
    $("#form-title").textContent = "Editar tarea";
    $("#btn-guardar").textContent = "Actualizar tarea";
    $("#btn-cancelar").hidden = false;
    campos.nombre.focus();
  }

  // RF04 - Eliminar (confirmación en dos clics, sin ventanas emergentes)
  if (e.target.classList.contains("btn-eliminar")) {
    if (e.target.dataset.confirm !== "1") {
      e.target.dataset.confirm = "1";
      e.target.textContent = "¿Confirmar?";
      setTimeout(() => {
        e.target.dataset.confirm = "";
        e.target.textContent = "Eliminar";
      }, 3000);
      return;
    }
    try {
      const data = await api(`/api/tasks/${id}`, { method: "DELETE" });
      toast(data.mensaje);
      if (campos.id.value === id) limpiarFormulario();
      cargar();
    } catch (err) {
      toast(err.message, true);
    }
  }
});

// RF05 - Cambiar estado
lista.addEventListener("change", async (e) => {
  if (!e.target.classList.contains("estado-select")) return;
  const id = e.target.closest(".task").dataset.id;
  try {
    const data = await api(`/api/tasks/${id}/estado`, {
      method: "PATCH",
      body: JSON.stringify({ estado: e.target.value }),
    });
    toast(data.mensaje);
    cargar();
  } catch (err) {
    toast(err.message, true);
  }
});

$("#filtro-estado").addEventListener("change", cargar);
$("#filtro-prioridad").addEventListener("change", cargar);

cargar();
