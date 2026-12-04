import os
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
import paho.mqtt.client as mqtt
import json
import asyncio
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
import psycopg
from fastapi.middleware.cors import CORSMiddleware
import joblib
import pandas as pd
from pathlib import Path
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

chemin_modele = (
    Path(__file__).resolve().parent.parent
    / "ml"
    / "modele_parking.joblib"
)

modele_ia = joblib.load(chemin_modele)

clients_websocket = set()
boucle_principale = None

async def diffuser_evenement(message):
    for client in list(clients_websocket):
        try:
            await client.send_json(message)
        except Exception:
            clients_websocket.discard(client)

def connexion_db():
    return psycopg.connect(
        host="localhost",
        port=5433,
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD")
    )

def enregistrer_prediction(curseur, date_bilan, occupation, arrivees, departs):

    if not 8 <= date_bilan.hour <= 23:
        return

    donnees = pd.DataFrame([{
        "heure": date_bilan.hour,
        "occupation_totale": occupation,
        "arrivees": arrivees,
        "departs": departs
    }])

    prediction = round(float(modele_ia.predict(donnees)[0]))

    date_prediction = date_bilan + timedelta(hours=1)

    curseur.execute("""
        INSERT INTO predictions
        (date_prediction, date_source, occupation_predite)
        VALUES (%s, %s, %s)
        ON CONFLICT (date_prediction) DO NOTHING
    """, (date_prediction, date_bilan, prediction))

def enregistrer_bilan(message):
    date_bilan = datetime.fromisoformat(message["date_simulee"])
    heure_precedente = date_bilan - timedelta(hours=1)

    with connexion_db() as connexion:
        with connexion.cursor() as curseur:

            # Calculer l'occupation actuelle
            curseur.execute("""
                SELECT COUNT(*) FROM places
                WHERE occupee = TRUE
            """)

            occupation = curseur.fetchone()[0]

            # Compter les arrivées et départs de l'heure
            curseur.execute("""
                SELECT
                    COUNT(*) FILTER (WHERE type_evenement = 'arrivee'),
                    COUNT(*) FILTER (WHERE type_evenement = 'depart')
                FROM evenements
                WHERE date_simulee >= %s
                AND date_simulee < %s
            """, (heure_precedente, date_bilan))

            arrivees, departs = curseur.fetchone()

            # Enregistrer le bilan horaire
            curseur.execute("""
                INSERT INTO historique_horaire
                (date_simulee, occupation_totale, arrivees, departs)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (date_simulee) DO NOTHING
            """, (date_bilan, occupation, arrivees, departs))
            if curseur.rowcount == 1:
                enregistrer_prediction(
                    curseur, date_bilan, occupation, arrivees, departs
                )

    print(f"Bilan horaire enregistré : {date_bilan}")

def on_message(client, userdata, msg):
    debut_traitement = time.time() * 1000

    try:
        message = json.loads(msg.payload.decode())
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Erreur : message JSON invalide.")
        return

    print(message)
    if msg.topic == "smartpark/bilan":
        try:
            enregistrer_bilan(message)
        except (KeyError, ValueError, TypeError, psycopg.Error) as erreur:
            print(f"Erreur bilan : {erreur}")
        return

    if not isinstance(message, dict) or "place" not in message or "occupee" not in message:
        print("Erreur : format du message incorrect.")
        return

    numero = message["place"]
    occupee = message["occupee"]
    date_simulee = message.get("date_simulee")

    if type(numero) is not int:
        print("Erreur : le numéro de place doit être un entier.")
        return

    if numero not in parking:
        print(f"Erreur : la place {numero} n'existe pas.")
        return

    if not isinstance(occupee, bool):
        print("Erreur : l'état doit être True ou False.")
        return

    # Récupérer l'ancien état depuis PostgreSQL
    with connexion_db() as connexion:
        with connexion.cursor() as curseur:
            curseur.execute(
                "SELECT occupee FROM places WHERE numero = %s FOR UPDATE",
                (numero,)
            )

            resultat = curseur.fetchone()

            if resultat is None:
                print(f"Erreur : place {numero} introuvable en base.")
                return

            ancien_etat = resultat[0]

            # Enregistrer uniquement les changements réels
            if ancien_etat != occupee:

                # Mettre à jour l'état de la place
                curseur.execute(
                    "UPDATE places SET occupee = %s WHERE numero = %s",
                    (occupee, numero)
                )

                # Déterminer le type d'événement
                type_evenement = "arrivee" if occupee else "depart"
                # Calculer le nombre total de places occupées
                curseur.execute("""
                    SELECT COUNT(*)
                    FROM places
                    WHERE occupee = TRUE
                """)

                occupation_totale = curseur.fetchone()[0]
                # Enregistrer l'événement
                curseur.execute(
                    """
                    INSERT INTO evenements
                    (numero_place, type_evenement, date_simulee, occupation_totale)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (numero, type_evenement, date_simulee, occupation_totale)
                )

                print(
                    f"Événement enregistré : {type_evenement} "
                    f"- Place {numero}"
                )

    # Synchroniser le dictionnaire Python
    parking[numero] = occupee
    if ancien_etat != occupee and boucle_principale is not None:
        asyncio.run_coroutine_threadsafe(
            diffuser_evenement({
                "place": numero,
                "occupee": occupee,
                "timestamp": debut_traitement
            }),
            boucle_principale
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global boucle_principale
    boucle_principale = asyncio.get_running_loop()

    # Récupérer les places enregistrées dans PostgreSQL
    with connexion_db() as connexion:
        with connexion.cursor() as curseur:
            curseur.execute("SELECT numero, occupee FROM places")
            resultats = curseur.fetchall()

            for numero, occupee in resultats:
                parking[numero] = occupee

    print("Parking chargé depuis PostgreSQL !")

    client_mqtt.connect("localhost", 1883)
    client_mqtt.subscribe("smartpark/places", qos=1)
    client_mqtt.subscribe("smartpark/bilan", qos=1)
    client_mqtt.loop_start()

    yield

    client_mqtt.disconnect()
    client_mqtt.loop_stop()

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

parking = {}

for numero in range(1, 51):
    parking[numero] = False

client_mqtt = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client_mqtt.on_message = on_message


@app.get("/")
def accueil():
    return {"message": "Bienvenue sur SmartPark 360"}

@app.get("/parking")
def informations_parking():
    places_occupees = sum(parking.values())
    places_libres = len(parking) - places_occupees

    return {
        "total_places": len(parking),
        "places_libres": places_libres,
        "places_occupees": places_occupees
    }

@app.get("/parking/places")
def liste_places():
    return parking

@app.get("/parking/places/{numero}")
def detail_place(numero: int):
    if numero not in parking:
        raise HTTPException(
            status_code=404,
            detail="Cette place n'existe pas"
        )

    return {
        "numero": numero,
        "occupee": parking[numero]
    }

@app.get("/parking/evenements")
def obtenir_evenements():
    with connexion_db() as connexion:
        with connexion.cursor() as curseur:
            curseur.execute("""
                SELECT id, numero_place, type_evenement, date_evenement
                FROM evenements
                ORDER BY id DESC
                LIMIT 20
            """)

            lignes = curseur.fetchall()

    return [
        {
            "id": ligne[0],
            "place": ligne[1],
            "type": ligne[2],
            "date": ligne[3].isoformat()
        }
        for ligne in lignes
    ]

@app.get("/parking/derniere-date")
def derniere_date():
    with connexion_db() as connexion:
        with connexion.cursor() as curseur:
            curseur.execute("""
                SELECT MAX(date_simulee)
                FROM historique_horaire
            """)
            date = curseur.fetchone()[0]

    return {
        "derniere_date": date.isoformat() if date else None
    }

@app.get("/parking/prediction")
def prediction_parking():

    with connexion_db() as connexion:
        with connexion.cursor() as curseur:
            curseur.execute("""
                SELECT date_simulee, occupation_totale,
                       arrivees, departs
                FROM historique_horaire
                ORDER BY date_simulee DESC
                LIMIT 1
            """)

            bilan = curseur.fetchone()

    if bilan is None:
        raise HTTPException(
            status_code=404,
            detail="Aucun historique disponible"
        )

    date_simulee, occupation, arrivees, departs = bilan
    if not 8 <= date_simulee.hour <= 23:
        return {
            "prediction_disponible": False,
            "message": "Heure hors de la période d'entraînement"
        }

    donnees = pd.DataFrame([{
        "heure": date_simulee.hour,
        "occupation_totale": occupation,
        "arrivees": arrivees,
        "departs": departs
    }])

    prediction = modele_ia.predict(donnees)[0]

    occupation_predite = round(float(prediction))

    return {
        "date_actuelle": date_simulee.isoformat(),
        "date_prediction": (
            date_simulee + timedelta(hours=1)
        ).isoformat(),
        "occupation_actuelle": occupation,
        "occupation_predite": occupation_predite,
        "places_libres_predites": 50 - occupation_predite,
        "taux_occupation_predit": occupation_predite / 50 * 100,
        "prediction_disponible": True,
    }

@app.get("/parking/predictions/historique")
def historique_predictions():

    with connexion_db() as connexion:
        with connexion.cursor() as curseur:
            curseur.execute("""
                SELECT
                    p.date_prediction,
                    p.occupation_predite,
                    h.occupation_totale,
                    ABS(p.occupation_predite - h.occupation_totale)
                FROM predictions p
                JOIN historique_horaire h
                    ON p.date_prediction = h.date_simulee
                ORDER BY p.date_prediction DESC
                LIMIT 24
            """)

            resultats = curseur.fetchall()

    return [
        {
            "date": ligne[0].isoformat(),
            "prediction": ligne[1],
            "reelle": ligne[2],
            "erreur": ligne[3]
        }
        for ligne in reversed(resultats)
    ]

@app.websocket("/ws/parking")
async def websocket_parking(websocket: WebSocket):
    await websocket.accept()
    clients_websocket.add(websocket)

    try:
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        print("Client WebSocket déconnecté")

    finally:
        clients_websocket.discard(websocket)