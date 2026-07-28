import pytest
from datetime import date, timedelta


class TestCronograma:
    def test_create_cronograma(self, client, db, project, headers_sa):
        response = client.post(
            "/cronogramas/",
            json={
                "project_id": project.id,
                "fecha_inicio": str(date.today()),
                "fecha_fin": str(date.today() + timedelta(days=30)),
            },
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_list_cronogramas(self, client, db, cronograma, headers_sa):
        response = client.get("/cronogramas/", headers=headers_sa)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_cronograma(self, client, db, cronograma, headers_sa):
        response = client.get(f"/cronogramas/{cronograma.id}", headers=headers_sa)
        assert response.status_code == 200

    def test_cerrar_cronograma(self, client, db, cronograma, headers_sa):
        response = client.patch(
            f"/cronogramas/{cronograma.id}/cerrar", headers=headers_sa
        )
        assert response.status_code in (200, 403, 404)


class TestFases:
    def test_create_fase(self, client, db, project, headers_sa):
        response = client.post(
            "/fases/",
            json={"nombre": "Nueva Fase", "project_id": project.id, "orden": 1},
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_list_fases(self, client, db, fase, headers_sa):
        response = client.get("/fases/", headers=headers_sa)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_fases_by_project(self, client, db, fase, project, headers_sa):
        response = client.get(f"/fases/?project_id={project.id}", headers=headers_sa)
        assert response.status_code == 200


class TestEtapas:
    def test_create_etapa(self, client, db, fase, headers_sa):
        response = client.post(
            "/etapas/",
            json={"nombre": "Nueva Etapa", "fase_id": fase.id, "orden": 1},
            headers=headers_sa,
        )
        assert response.status_code == 200

    def test_list_etapas(self, client, db, etapa, headers_sa):
        response = client.get("/etapas/", headers=headers_sa)
        assert response.status_code == 200

    def test_list_etapas_by_fase(self, client, db, etapa, fase, headers_sa):
        response = client.get(f"/etapas/?fase_id={fase.id}", headers=headers_sa)
        assert response.status_code == 200
