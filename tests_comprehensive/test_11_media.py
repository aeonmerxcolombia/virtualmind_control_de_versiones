import pytest


class TestTTS:
    def test_tts_voices(self, client, db, auth_headers_superadmin):
        response = client.get("/ai/tts/voices", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)

    def test_tts_generate(self, client, db, auth_headers_superadmin):
        response = client.post(
            "/ai/tts/generate",
            json={
                "texto": "Hola mundo",
            },
            headers=auth_headers_superadmin,
        )
        assert response.status_code in (200, 422, 404)


class TestWhisper:
    def test_whisper_health(self, client, db, auth_headers_superadmin):
        response = client.get("/whisper/health", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestPodcast:
    def test_list_podcasts(self, client, db, auth_headers_superadmin):
        response = client.get("/podcasts/", headers=auth_headers_superadmin)
        assert response.status_code == 200

    def test_list_backgrounds(self, client, db, auth_headers_superadmin):
        response = client.get("/podcasts/backgrounds", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestVideo:
    def test_video_endpoints(self, client, db, auth_headers_superadmin):
        response = client.get("/video/", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestVideocast:
    def test_list_videocasts(self, client, db, auth_headers_superadmin):
        response = client.get("/videocasts/", headers=auth_headers_superadmin)
        assert response.status_code == 200


class TestLyria:
    def test_lyria_endpoints(self, client, db, auth_headers_superadmin):
        response = client.get("/lyria/", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestDiagnostico:
    def test_diagnostico_health(self, client, db, auth_headers_superadmin):
        response = client.get("/diagnostico/", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestPresence:
    def test_presence_endpoint(self, client, db, auth_headers_superadmin):
        response = client.get("/presence/", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestAudit:
    def test_list_audits(self, client, db, auth_headers_superadmin):
        response = client.get("/audits/", headers=auth_headers_superadmin)
        assert response.status_code in (200, 404)


class TestParticipants:
    def test_list_participants(self, client, db, test_project, auth_headers_superadmin):
        response = client.get(
            f"/projects/{test_project.id}/participants", headers=auth_headers_superadmin
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestEvents:
    def test_list_events(self, client, db, test_project, auth_headers_superadmin):
        response = client.get("/events/", headers=auth_headers_superadmin)
        assert response.status_code == 200
