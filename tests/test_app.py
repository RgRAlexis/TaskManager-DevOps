"""Pruebas unitarias de TaskManager (pytest).

Cada prueba usa una base de datos SQLite temporal e independiente.
Los nombres de las pruebas están ligados a los casos de prueba CP01-CP07.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})
    with app.test_client() as c:
        yield c


def crear(client, **kwargs):
    datos = {"nombre": "Realizar actividad DevOps", "descripcion": "Fase 1", "prioridad": "Alta"}
    datos.update(kwargs)
    return client.post("/api/tasks", json=datos)


# Ejemplo del documento (prueba básica de estructura)
def test_registro_tarea():
    tarea = {"nombre": "Realizar actividad DevOps", "estado": "Pendiente"}
    assert tarea["nombre"] == "Realizar actividad DevOps"
    assert tarea["estado"] == "Pendiente"


# CP01 - Registrar una tarea
def test_cp01_registrar_tarea(client):
    resp = crear(client)
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["mensaje"] == "Tarea registrada correctamente."
    assert data["tarea"]["nombre"] == "Realizar actividad DevOps"
    assert data["tarea"]["estado"] == "Pendiente"  # estado por defecto


# CP02 - Registrar una tarea sin nombre
@pytest.mark.parametrize("nombre", ["", "   ", None])
def test_cp02_registrar_sin_nombre(client, nombre):
    resp = crear(client, nombre=nombre)
    assert resp.status_code == 400
    assert "obligatorio" in resp.get_json()["error"]


def test_registrar_sin_descripcion_no_falla(client):
    resp = client.post("/api/tasks", json={"nombre": "Solo nombre"})
    assert resp.status_code == 201
    assert resp.get_json()["tarea"]["descripcion"] == ""


def test_registrar_sin_json(client):
    resp = client.post("/api/tasks", data="texto", content_type="text/plain")
    assert resp.status_code == 400


# CP03 - Consultar tareas
def test_cp03_consultar_tareas(client):
    crear(client, nombre="Tarea A")
    crear(client, nombre="Tarea B", prioridad="Baja")
    resp = client.get("/api/tasks")
    assert resp.status_code == 200
    nombres = [t["nombre"] for t in resp.get_json()]
    assert set(nombres) == {"Tarea A", "Tarea B"}
    assert nombres[0] == "Tarea A"  # ordenadas por prioridad (Alta primero)


def test_consultar_lista_vacia(client):
    assert client.get("/api/tasks").get_json() == []


def test_filtrar_por_estado_y_prioridad(client):
    crear(client, nombre="A", prioridad="Alta")
    crear(client, nombre="B", prioridad="Baja", estado="Terminada")
    assert [t["nombre"] for t in client.get("/api/tasks?prioridad=Baja").get_json()] == ["B"]
    assert [t["nombre"] for t in client.get("/api/tasks?estado=Pendiente").get_json()] == ["A"]


# CP04 - Editar una tarea
def test_cp04_editar_tarea(client):
    tid = crear(client).get_json()["tarea"]["id"]
    resp = client.put(f"/api/tasks/{tid}", json={"nombre": "Nombre editado", "descripcion": "Nueva"})
    assert resp.status_code == 200
    tarea = client.get(f"/api/tasks/{tid}").get_json()
    assert tarea["nombre"] == "Nombre editado"
    assert tarea["descripcion"] == "Nueva"
    assert tarea["prioridad"] == "Alta"  # lo no enviado se conserva


def test_editar_con_nombre_vacio(client):
    tid = crear(client).get_json()["tarea"]["id"]
    assert client.put(f"/api/tasks/{tid}", json={"nombre": ""}).status_code == 400


def test_editar_inexistente(client):
    assert client.put("/api/tasks/999", json={"nombre": "X"}).status_code == 404


# CP05 - Eliminar una tarea
def test_cp05_eliminar_tarea(client):
    tid = crear(client).get_json()["tarea"]["id"]
    assert client.delete(f"/api/tasks/{tid}").status_code == 200
    assert client.get(f"/api/tasks/{tid}").status_code == 404
    assert client.get("/api/tasks").get_json() == []


def test_eliminar_inexistente(client):
    assert client.delete("/api/tasks/999").status_code == 404


# CP06 - Cambiar estado
@pytest.mark.parametrize("estado", ["Pendiente", "En proceso", "Terminada"])
def test_cp06_cambiar_estado(client, estado):
    tid = crear(client).get_json()["tarea"]["id"]
    resp = client.patch(f"/api/tasks/{tid}/estado", json={"estado": estado})
    assert resp.status_code == 200
    # El cambio se refleja en el listado
    assert client.get("/api/tasks").get_json()[0]["estado"] == estado


def test_cambiar_estado_invalido(client):
    tid = crear(client).get_json()["tarea"]["id"]
    assert client.patch(f"/api/tasks/{tid}/estado", json={"estado": "Cancelada"}).status_code == 400


# CP07 - Seleccionar prioridad
@pytest.mark.parametrize("prioridad", ["Alta", "Media", "Baja"])
def test_cp07_prioridad(client, prioridad):
    resp = crear(client, prioridad=prioridad)
    assert resp.get_json()["tarea"]["prioridad"] == prioridad


def test_prioridad_invalida(client):
    assert crear(client, prioridad="Urgente").status_code == 400


# Estadísticas y monitoreo
def test_stats(client):
    crear(client)
    crear(client, estado="Terminada")
    data = client.get("/api/stats").get_json()
    assert data["total"] == 2
    assert data["por_estado"]["Terminada"] == 1


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"


def test_pagina_principal(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"TaskManager" in resp.data
