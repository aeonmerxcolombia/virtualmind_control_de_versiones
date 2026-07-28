import pytest


class TestRoles:
    def test_list_roles(self, client, db, role_superadmin, headers_sa):
        response = client.get("/roles/", headers=headers_sa)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_role(self, client, db, headers_sa):
        response = client.post(
            "/roles/", json={"name": "test-role-new"}, headers=headers_sa
        )
        assert response.status_code == 200

    def test_get_role(self, client, db, role_superadmin, headers_sa):
        response = client.get(f"/roles/{role_superadmin.id}", headers=headers_sa)
        assert response.status_code == 200

    def test_delete_role(self, client, db, role_abogado, headers_sa):
        response = client.delete(f"/roles/{role_abogado.id}", headers=headers_sa)
        assert response.status_code == 200

    def test_roles_no_auth(self, client, db):
        response = client.get("/roles/")
        assert response.status_code in (401, 403)


class TestPermissions:
    def test_list_permissions(self, client, db, permission, headers_sa):
        response = client.get("/permissions/", headers=headers_sa)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_permission(self, client, db, headers_sa):
        response = client.post(
            "/permissions/",
            json={"name": "new.perm", "description": "test"},
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_delete_permission(self, client, db, permission, headers_sa):
        response = client.delete(f"/permissions/{permission.id}", headers=headers_sa)
        assert response.status_code == 200
