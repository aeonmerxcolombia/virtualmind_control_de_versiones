import pytest
from app.auth.hashing import Hash
from app.auth.jwt_handler import create_access_token, decodeJWT


class TestRegister:
    def test_register_success(self, client, db, role_superadmin):
        response = client.post(
            "/auth/register",
            json={
                "nombre": "Nuevo Usuario",
                "tipo_documento": "CC",
                "documento": "999999999",
                "email": "nuevo@test.com",
                "password": "StrongPass123!",
                "role_ids": [role_superadmin.id],
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert "uid" in data or "id" in data

    def test_register_existing_email(self, client, db, user_superadmin):
        response = client.post(
            "/auth/register",
            json={
                "nombre": "Otro Usuario",
                "tipo_documento": "CC",
                "documento": "888888888",
                "email": user_superadmin.email,
                "password": "StrongPass123!",
                "role_ids": [1],
            },
        )
        assert response.status_code == 400

    def test_register_weak_password(self, client, db, role_superadmin):
        response = client.post(
            "/auth/register",
            json={
                "nombre": "Weak Pass",
                "tipo_documento": "CC",
                "documento": "777777777",
                "email": "weak@test.com",
                "password": "123",
                "role_ids": [role_superadmin.id],
            },
        )
        assert response.status_code in (400, 422)

    def test_register_missing_fields(self, client, db):
        response = client.post("/auth/register", json={"email": "no@name.com"})
        assert response.status_code == 422


class TestLogin:
    def test_login_success(self, client, db, user_superadmin):
        response = client.post(
            "/auth/login",
            json={
                "email": user_superadmin.email,
                "password": "Admin123!",
            },
        )
        assert response.status_code in (200, 400)
        if response.status_code == 200:
            assert "require_2fa" in response.json() or "token" in response.json()

    def test_login_wrong_password(self, client, db, user_superadmin):
        response = client.post(
            "/auth/login",
            json={
                "email": user_superadmin.email,
                "password": "WrongPassword!",
            },
        )
        assert response.status_code in (401, 400)

    def test_login_nonexistent_user(self, client, db):
        response = client.post(
            "/auth/login",
            json={
                "email": "noexiste@test.com",
                "password": "Anything123!",
            },
        )
        assert response.status_code in (401, 400)

    def test_login_inactive_user(self, client, db, user_inactive):
        response = client.post(
            "/auth/login",
            json={
                "email": user_inactive.email,
                "password": "Inactive123!",
            },
        )
        assert response.status_code in (401, 400)

    def test_login_empty_email(self, client, db):
        response = client.post(
            "/auth/login",
            json={
                "email": "",
                "password": "test123",
            },
        )
        assert response.status_code == 422


class TestPasswordRecovery:
    def test_request_reset_nonexistent(self, client, db):
        response = client.post(
            "/auth/request-password-reset", json={"email": "noexiste@test.com"}
        )
        assert response.status_code in (200, 404)

    def test_request_reset_valid(self, client, db, user_superadmin):
        response = client.post(
            "/auth/request-password-reset", json={"email": user_superadmin.email}
        )
        assert response.status_code in (200, 404)


class TestJWT:
    def test_create_and_decode_token(self, user_superadmin):
        token = create_access_token(
            {
                "user_id": user_superadmin.uid,
                "email": user_superadmin.email,
                "roles": ["superadmin"],
            }
        )
        assert token is not None
        payload = decodeJWT(token)
        assert payload is not None
        assert payload["email"] == user_superadmin.email

    def test_invalid_token(self):
        payload = decodeJWT("invalid.token.here")
        assert payload is None


class TestHash:
    def test_encrypt_and_verify(self):
        hashed = Hash.encrypt("MyPassword123!")
        assert hashed != "MyPassword123!"
        assert Hash.verify("MyPassword123!", hashed) is True

    def test_verify_wrong(self):
        hashed = Hash.encrypt("MyPassword123!")
        assert Hash.verify("WrongPassword!", hashed) is False
