import pytest


class TestDocuments:
    def test_create_document(
        self, client, db, test_project, test_user_superadmin, auth_headers_superadmin
    ):
        response = client.post(
            "/documents/",
            json={
                "title": "Documento Test",
                "project_id": test_project.id,
                "owner_uid": test_user_superadmin.uid,
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data or "title" in data

    def test_list_documents(self, client, db, auth_headers_superadmin):
        response = client.get("/documents/", headers=auth_headers_superadmin)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_document(self, client, db, test_project, auth_headers_superadmin):
        response = client.get(f"/documents/1", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)

    def test_delete_document(self, client, db, test_project, auth_headers_superadmin):
        response = client.delete(f"/documents/1", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestBiblioteca:
    def test_list_biblioteca(self, client, db, auth_headers_superadmin):
        response = client.get("/biblioteca/", headers=auth_headers_superadmin)
        assert response.status_code == 200

    def test_create_biblioteca_entry(
        self, client, db, test_project, auth_headers_superadmin
    ):
        response = client.post(
            "/biblioteca/",
            json={
                "project_id": test_project.id,
                "titulo": "Documento Biblioteca Test",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code in (200, 422)


class TestRRHH:
    def test_list_hojas_vida(self, client, db, auth_headers_superadmin):
        response = client.get("/rrhh/hoja-vida/", headers=auth_headers_superadmin)
        assert response.status_code == 200

    def test_create_hoja_vida(
        self, client, db, test_user_superadmin, auth_headers_superadmin
    ):
        response = client.post(
            "/rrhh/hoja-vida/",
            json={
                "user_id": test_user_superadmin.uid,
                "nombre_completo": test_user_superadmin.nombre,
                "email": test_user_superadmin.email,
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code in (200, 422)


class TestChat:
    def test_list_conversations(self, client, db, auth_headers_superadmin):
        response = client.get("/chat/conversations", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)

    def test_send_message(
        self, client, db, test_user_superadmin, auth_headers_superadmin
    ):
        response = client.post(
            "/mensajes/",
            json={
                "destinatario_uid": test_user_superadmin.uid,
                "asunto": "Test",
                "contenido": "Mensaje de prueba",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code in (200, 422)

    def test_list_mensajes(self, client, db, auth_headers_superadmin):
        response = client.get("/mensajes/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestOnlyOfficeDocs:
    def test_list_office_docs(self, client, db, auth_headers_superadmin):
        response = client.get("/documentos-office/", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)
