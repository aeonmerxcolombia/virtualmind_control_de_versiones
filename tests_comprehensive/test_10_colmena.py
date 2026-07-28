import pytest
from unittest.mock import patch


class TestColmenaHealth:
    def test_health_endpoint(self, client, db, auth_headers_superadmin):
        response = client.get("/colmena/health", headers=auth_headers_superadmin)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

    def test_health_no_auth(self, client, db):
        response = client.get("/colmena/health")
        assert response.status_code == 401


class TestColmenaPermissions:
    def test_permissions_endpoint(self, client, db, auth_headers_superadmin):
        response = client.get("/colmena/permissions", headers=auth_headers_superadmin)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict) or isinstance(data, list)


class TestColmenaNLU:
    @patch("app.colmena.dispatcher.IntentClassifier.classify")
    def test_nlu_classification(
        self, mock_classify, client, db, auth_headers_superadmin
    ):
        mock_classify.return_value = {"intent": "get_projects", "confidence": 0.95}
        response = client.post(
            "/colmena/nlu",
            json={"text": "lista proyectos"},
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200


class TestColmenaExecute:
    def test_execute_get_projects(
        self, client, db, test_project, auth_headers_superadmin
    ):
        response = client.post(
            "/colmena/execute",
            json={"tool": "get_projects", "params": {}},
            headers=auth_headers_superadmin,
        )
        assert response.status_code == 200

    def test_execute_unknown_tool(self, client, db, auth_headers_superadmin):
        response = client.post(
            "/colmena/execute",
            json={"tool": "unknown_tool", "params": {}},
            headers=auth_headers_superadmin,
        )
        assert response.status_code in (200, 404, 422)


class TestColmenaWebSocket:
    def test_websocket_sin_token(self, client, db):
        with pytest.raises(Exception):
            with client.websocket_connect("/ws/agent/superadmin"):
                pass

    def test_websocket_token_invalido(self, client, db):
        with pytest.raises(Exception):
            with client.websocket_connect("/ws/agent/superadmin?token=invalid"):
                pass
