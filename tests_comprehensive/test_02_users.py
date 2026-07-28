import pytest


class TestListUsers:
    def test_list_users_authenticated(self, client, db, user_superadmin, headers_sa):
        response = client.get("/users/", headers=headers_sa)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_list_users_unauthenticated(self, client, db):
        response = client.get("/users/")
        assert response.status_code == 401

    def test_list_users_filter_by_role(
        self,
        client,
        db,
        user_superadmin,
        user_regular,
        headers_sa,
    ):
        response = client.get("/users/", headers=headers_sa)
        assert response.status_code == 200
        data = response.json()
        assert any(u.get("email") == "admin@test.com" for u in data)
        assert any(u.get("email") == "regular@test.com" for u in data)


class TestCreateUser:
    def test_create_user_success(self, client, db, headers_sa):
        response = client.post(
            "/users/",
            json={
                "nombre": "Created User",
                "tipo_documento": "CC",
                "documento": "555555555",
                "email": "created@test.com",
                "password": "CreatePass123!",
            },
            headers=headers_sa,
        )
        assert response.status_code == 200
        data = response.json()
        assert "uid" in data or "id" in data

    def test_create_user_no_auth(self, client, db):
        response = client.post(
            "/users/",
            json={
                "nombre": "No Auth",
                "tipo_documento": "CC",
                "documento": "444444444",
                "email": "noauth@test.com",
                "password": "NoAuth123!",
            },
        )
        assert response.status_code == 401

    def test_create_duplicate_email(self, client, db, user_superadmin, headers_sa):
        response = client.post(
            "/users/",
            json={
                "nombre": "Duplicate",
                "tipo_documento": "CC",
                "documento": "333333333",
                "email": user_superadmin.email,
                "password": "DupPass123!",
            },
            headers=headers_sa,
        )
        assert response.status_code == 400

    def test_create_user_invalid_data(self, client, db, headers_sa):
        response = client.post(
            "/users/",
            json={
                "nombre": "",
                "email": "not-an-email",
            },
            headers=headers_sa,
        )
        assert response.status_code == 422


class TestGetUser:
    def test_get_user_by_uid(self, client, db, user_superadmin, headers_sa):
        response = client.get(f"/users/{user_superadmin.uid}", headers=headers_sa)
        assert response.status_code == 200
        data = response.json()
        assert data.get("email") == user_superadmin.email

    def test_get_user_not_found(self, client, db, headers_sa):
        response = client.get("/users/nonexistent-uid-999", headers=headers_sa)
        assert response.status_code == 404

    def test_get_user_no_auth(self, client, db, user_superadmin):
        response = client.get(f"/users/{user_superadmin.uid}")
        assert response.status_code == 401


class TestUpdateUser:
    def test_update_user_name(self, client, db, user_superadmin, headers_sa):
        response = client.patch(
            f"/users/{user_superadmin.uid}",
            json={"nombre": "Nombre Actualizado"},
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_update_user_status(self, client, db, user_superadmin, headers_sa):
        response = client.patch(
            f"/users/{user_superadmin.uid}",
            json={"estado": False},
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_update_nonexistent_user(self, client, db, headers_sa):
        response = client.patch(
            "/users/nonexistent-uid-999",
            json={"nombre": "No existe"},
            headers=headers_sa,
        )
        assert response.status_code == 404


class TestDeleteUser:
    def test_delete_user(self, client, db, user_regular, headers_sa):
        response = client.delete(f"/users/{user_regular.uid}", headers=headers_sa)
        assert response.status_code == 200

    def test_delete_nonexistent(self, client, db, headers_sa):
        response = client.delete("/users/nonexistent-uid-999", headers=headers_sa)
        assert response.status_code == 404

    def test_delete_no_auth(self, client, db, user_superadmin):
        response = client.delete(f"/users/{user_superadmin.uid}")
        assert response.status_code == 401


class TestCheckEmail:
    def test_check_email_exists(self, client, db, user_superadmin):
        response = client.get(f"/users/check-email?email={user_superadmin.email}")
        assert response.status_code == 200
        data = response.json()
        assert data.get("exists") is True

    def test_check_email_not_exists(self, client, db):
        response = client.get("/users/check-email?email=noexiste@test.com")
        assert response.status_code == 200
        data = response.json()
        assert data.get("exists") is False
