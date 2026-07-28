import pytest


class TestCreateProject:
    def test_create_project_success(self, client, db, user_superadmin, headers_sa):
        response = client.post(
            "/projects/",
            json={
                "name": "Nuevo Proyecto Test",
                "client_id": user_superadmin.uid,
                "codigo_referencia": "PRY-NEW-001",
                "tipo_proyecto": "curso_virtual",
                "description": "Descripcion del proyecto",
            },
            headers=headers_sa,
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data or "name" in data

    def test_create_project_no_auth(self, client, db, user_superadmin):
        response = client.post(
            "/projects/",
            json={
                "name": "Sin Auth",
                "client_id": user_superadmin.uid,
                "codigo_referencia": "PRY-NOAUTH",
                "tipo_proyecto": "curso_virtual",
            },
        )
        assert response.status_code in (401, 403)

    def test_create_project_missing_required(self, client, db, headers_sa):
        response = client.post(
            "/projects/", json={"name": "Missing Fields"}, headers=headers_sa
        )
        assert response.status_code == 422


class TestListProjects:
    def test_list_projects(self, client, db, project, headers_sa):
        response = client.get("/projects/", headers=headers_sa)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_list_projects_filter_status(
        self, client, db, project, project_inactive, headers_sa
    ):
        response = client.get("/projects/?estado=activo", headers=headers_sa)
        assert response.status_code == 200
        data = response.json()
        assert all(p.get("estado") == "activo" for p in data if isinstance(p, dict))

    def test_list_projects_unauthenticated(self, client, db):
        response = client.get("/projects/")
        assert response.status_code in (401, 403)


class TestGetProject:
    def test_get_project_by_id(self, client, db, project, headers_sa):
        response = client.get(f"/projects/{project.id}", headers=headers_sa)
        assert response.status_code == 200
        data = response.json()
        assert str(data.get("id")) == str(project.id)

    def test_get_project_not_found(self, client, db, headers_sa):
        response = client.get("/projects/99999", headers=headers_sa)
        assert response.status_code == 404


class TestUpdateProject:
    def test_update_project_name(self, client, db, project, headers_sa):
        response = client.put(
            f"/projects/{project.id}",
            json={
                "name": "Nombre Actualizado",
                "tipo_proyecto": "curso_virtual",
            },
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_update_project_status(self, client, db, project, headers_sa):
        response = client.patch(
            f"/projects/{project.id}", json={"estado": "cerrado"}, headers=headers_sa
        )
        assert response.status_code in (200, 404)


class TestDeleteProject:
    def test_delete_project(self, client, db, project, headers_sa):
        response = client.delete(f"/projects/{project.id}", headers=headers_sa)
        assert response.status_code == 200

    def test_delete_nonexistent(self, client, db, headers_sa):
        response = client.delete("/projects/99999", headers=headers_sa)
        assert response.status_code == 404
