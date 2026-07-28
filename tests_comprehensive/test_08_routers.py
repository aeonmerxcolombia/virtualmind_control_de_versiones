import pytest


class TestNotifications:
    def test_list_notifications(
        self, client, db, test_user_superadmin, auth_headers_superadmin
    ):
        response = client.get("/notifications/", headers=auth_headers_superadmin)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestFolders:
    def test_create_folder(self, client, db, auth_headers_superadmin):
        response = client.post(
            "/folders/",
            json={
                "nombre": "Carpeta de Prueba",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_folders(self, client, db, auth_headers_superadmin):
        response = client.get("/folders/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestProfile:
    def test_get_profile(
        self, client, db, test_user_superadmin, auth_headers_superadmin
    ):
        response = client.get("/profiles/", headers=auth_headers_superadmin)
        assert response.status_code == 200

    def test_update_profile(
        self, client, db, test_user_superadmin, auth_headers_superadmin
    ):
        response = client.put(
            "/profiles/",
            json={"nombre": "Perfil Actualizado"},
            headers=auth_headers_superadmin,
        )
        assert response.status_code in (200, 404)


class TestModules:
    def test_create_module(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/modules/",
            json={
                "name": "Modulo Test",
                "project_id": test_project.id,
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_modules(self, client, db, auth_headers_superadmin):
        response = client.get("/modules/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestUnits:
    def test_create_unit(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/units/",
            json={
                "name": "Unidad Test",
                "project_id": test_project.id,
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_units(self, client, db, auth_headers_superadmin):
        response = client.get("/units/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestStudyPlan:
    def test_create_study_plan(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/study-plans/",
            json={
                "project_id": test_project.id,
                "title": "Plan de Estudio Test",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_study_plans(self, client, db, auth_headers_superadmin):
        response = client.get("/study-plans/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestLearningActivity:
    def test_create_activity(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/learning-activities/",
            json={
                "title": "Actividad Test",
                "project_id": test_project.id,
                "activity_type": "tarea",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_activities(self, client, db, auth_headers_superadmin):
        response = client.get("/learning-activities/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestEvaluaciones:
    def test_create_evaluacion(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/evaluaciones/",
            json={
                "nombre": "Evaluacion Test",
                "project_id": test_project.id,
                "tipo": "diagnostica",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_evaluaciones(self, client, db, auth_headers_superadmin):
        response = client.get("/evaluaciones/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestConfig:
    def test_get_config(self, client, db):
        response = client.get("/config/")
        assert response.status_code == 200

    def test_get_login_bg(self, client, db):
        response = client.get("/config/login-bg")
        assert response.status_code == 200


class TestContact:
    def test_send_contact_message(self, client, db):
        response = client.post(
            "/contact/",
            json={
                "nombre": "Usuario Contacto",
                "email": "contacto@test.com",
                "mensaje": "Mensaje de prueba desde test",
            },
        )
        assert response.status_code == 200


class TestResources:
    def test_create_resource(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/resources/",
            json={
                "title": "Recurso Test",
                "resource_type": "documento",
                "project_id": test_project.id,
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_list_resources(self, client, db, auth_headers_superadmin):
        response = client.get("/resources/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestBitacora:
    def test_get_bitacora(self, client, db, auth_headers_superadmin):
        response = client.get("/bitacora/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestSearch:
    def test_search_query(self, client, db, test_project, auth_headers_superadmin):
        response = client.get("/search/?q=Proyecto", headers=auth_headers_superadmin)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict) or isinstance(data, list)

    def test_search_empty_query(self, client, db, auth_headers_superadmin):
        response = client.get("/search/?q=", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestArchivos:
    def test_list_archivos(self, client, db, auth_headers_superadmin):
        response = client.get("/archivos/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestCompetencias:
    def test_create_competencia(
        self, client, db, test_project, auth_headers_superadmin
    ):
        response = client.post(
            "/competencias/",
            json={
                "nombre": "Competencia Test",
                "project_id": test_project.id,
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200


class TestSolicitudes:
    def test_create_solicitud(self, client, db, test_project, auth_headers_superadmin):
        response = client.post(
            "/solicitudes/",
            json={
                "project_id": test_project.id,
                "tipo_pieza": "imagen",
                "descripcion": "Solicitud de prueba",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200


class TestAI:
    def test_ai_health(self, client, db, auth_headers_superadmin):
        response = client.get("/ai/health", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestTareaIA:
    def test_list_tareas_ia(self, client, db, auth_headers_superadmin):
        response = client.get("/tareas-ia/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestVencimientos:
    def test_list_vencimientos(self, client, db, auth_headers_superadmin):
        response = client.get("/vencimientos/", headers=auth_headers_superadmin)
        assert response.status_code == 200
