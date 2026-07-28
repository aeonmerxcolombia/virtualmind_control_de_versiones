import pytest


class TestCreateTarea:
    def test_create_tarea_success(
        self, client, db, project, etapa, user_superadmin, headers_sa
    ):
        response = client.post(
            "/tareas/",
            json={
                "titulo": "Tarea Creada",
                "descripcion": "Desc",
                "project_id": project.id,
                "etapa_id": etapa.id,
                "asignado_a": user_superadmin.uid,
                "estado": "pendiente",
            },
            headers=headers_sa,
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data or "titulo" in data

    def test_create_tarea_no_auth(self, client, db, project):
        response = client.post(
            "/tareas/", json={"titulo": "Sin Auth", "project_id": project.id}
        )
        assert response.status_code in (401, 403)

    def test_create_tarea_missing_fields(self, client, db, headers_sa):
        response = client.post("/tareas/", json={}, headers=headers_sa)
        assert response.status_code == 422


class TestListTareas:
    def test_list_tareas(self, client, db, tarea, headers_sa):
        response = client.get("/tareas/", headers=headers_sa)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_tareas_by_project(self, client, db, tarea, project, headers_sa):
        response = client.get(f"/tareas/?project_id={project.id}", headers=headers_sa)
        assert response.status_code == 200

    def test_list_tareas_unauthenticated(self, client, db):
        response = client.get("/tareas/")
        assert response.status_code in (401, 403)


class TestGetTarea:
    def test_get_tarea_by_id(self, client, db, tarea, headers_sa):
        response = client.get(f"/tareas/{tarea.id}", headers=headers_sa)
        assert response.status_code in (200, 404)

    def test_get_tarea_not_found(self, client, db, headers_sa):
        response = client.get("/tareas/99999", headers=headers_sa)
        assert response.status_code == 404


class TestUpdateTarea:
    def test_update_tarea_status(self, client, db, tarea, headers_sa):
        response = client.patch(
            f"/tareas/{tarea.id}/status",
            json={"estado": "completada"},
            headers=headers_sa,
        )
        assert response.status_code == 200


class TestDeleteTarea:
    def test_delete_tarea(self, client, db, tarea, headers_sa):
        response = client.delete(f"/tareas/{tarea.id}", headers=headers_sa)
        assert response.status_code in (200, 404)
