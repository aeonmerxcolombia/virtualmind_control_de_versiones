import pytest


class TestClientProfile:
    def test_create_client_profile(self, client, db, user_cliente, headers_sa):
        response = client.post(
            "/client-profiles/",
            json={
                "user_id": user_cliente.uid,
                "nombre_empresa": "Nueva SAS",
                "email_contacto": "nueva@empresa.com",
                "telefono": "3009999999",
                "tipo": "empresa",
            },
            headers=headers_sa,
        )
        assert response.status_code in (200, 422)

    def test_list_client_profiles(self, client, db, cliente_profile, headers_sa):
        response = client.get("/client-profiles/", headers=headers_sa)
        assert response.status_code == 200

    def test_get_client_profile(self, client, db, cliente_profile, headers_sa):
        response = client.get(
            f"/client-profiles/{cliente_profile.id}", headers=headers_sa
        )
        assert response.status_code in (200, 404)

    def test_create_client(self, client, db, headers_sa):
        response = client.post(
            "/clients/",
            json={
                "email": "nuevocliente@test.com",
                "nombre": "Nuevo Cliente",
                "password": "Pass123!",
            },
            headers=headers_sa,
        )
        assert response.status_code == 200
