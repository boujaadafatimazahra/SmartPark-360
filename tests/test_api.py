
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from backend import main

client = TestClient(main.app)

@pytest.fixture(autouse=True)
def initialiser_parking(monkeypatch):
    parking = {numero: False for numero in range(1, 51)}
    parking[1] = True
    parking[2] = True
    monkeypatch.setattr(main, "parking", parking)

def test_accueil():
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert reponse.json()["message"] == "Bienvenue sur SmartPark 360"

def test_statistiques_parking():
    reponse = client.get("/parking")
    assert reponse.status_code == 200

    data = reponse.json()

    assert data["total_places"] == 50
    assert data["places_occupees"] == 2
    assert data["places_libres"] == 48

def test_liste_places():
    reponse = client.get("/parking/places")
    assert reponse.status_code == 200
    assert len(reponse.json()) == 50

def test_place_occupee():
    reponse = client.get("/parking/places/1")
    assert reponse.status_code == 200
    assert reponse.json()["occupee"] is True

def test_place_libre():
    reponse = client.get("/parking/places/3")
    assert reponse.status_code == 200
    assert reponse.json()["occupee"] is False

def test_place_inexistante():
    reponse = client.get("/parking/places/51")
    assert reponse.status_code == 404

def test_numero_invalide():
    reponse = client.get("/parking/places/abc")
    assert reponse.status_code == 422

def test_documentation_openapi():
    reponse = client.get("/openapi.json")
    assert reponse.status_code == 200
    assert "/parking" in reponse.json()["paths"]
    assert "/parking/prediction" in reponse.json()["paths"]

def test_prediction(monkeypatch):
    date = datetime(2026, 11, 25, 10, 0)

    connexion = MagicMock()
    curseur = connexion.__enter__.return_value.cursor.return_value.__enter__.return_value
    curseur.fetchone.return_value = (date, 25, 8, 5)

    monkeypatch.setattr(main, "connexion_db", lambda: connexion)

    reponse = client.get("/parking/prediction")
    assert reponse.status_code == 200

    data = reponse.json()

    assert data["prediction_disponible"] is True
    assert 0 <= data["occupation_predite"] <= 50
    assert data["date_prediction"] == (
        date + timedelta(hours=1)
    ).isoformat()

    assert (
        data["occupation_predite"]
        + data["places_libres_predites"]
    ) == 50

def test_websocket():
    with client.websocket_connect("/ws/parking") as websocket:
        message = {"place": 1, "occupee": True}

        websocket.portal.call(
            main.diffuser_evenement, message
        )

        assert websocket.receive_json() == message