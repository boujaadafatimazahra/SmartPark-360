
import random
import time
from datetime import datetime, timedelta
import paho.mqtt.client as mqtt
import json
import requests

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect("localhost", 1883)
client.loop_start()
# =====================================
# SMARTPARK 360 - SIMULATEUR IoT
# =====================================

# Nombre total de places
TOTAL_PLACES = 50
MODE_ENTRAINEMENT = False
NOMBRE_JOURS = 90 if MODE_ENTRAINEMENT else 1
DELAI = 0.05 if MODE_ENTRAINEMENT else 1

# Création des 50 places (toutes libres)
reponse = requests.get("http://127.0.0.1:8000/parking/places", timeout=5)
reponse.raise_for_status()

parking = {
    int(numero): occupee
    for numero, occupee in reponse.json().items()
}


# =====================================
# AFFICHAGE INITIAL
# =====================================

print("=== SMARTPARK 360 ===")

for numero, occupee in parking.items():
    if occupee:
        print(f"Place {numero} : Occupée")
    else:
        print(f"Place {numero} : Libre")


# =====================================
# FONCTION : ARRIVÉE D'UNE VOITURE
# =====================================

def voiture_arrive(date_simulee):
    places_libres = [
        numero for numero, occupee in parking.items()
        if not occupee
    ]

    if places_libres:
        numero = random.choice(places_libres)
        parking[numero] = True
        print(f"🚗 Arrivée : place {numero} occupée")
        message = {
            "place": numero,
            "occupee": True,
            "date_simulee": date_simulee.isoformat()
        }
        info = client.publish("smartpark/places", json.dumps(message),qos=1)
        info.wait_for_publish()
    else:
        print("Parking complet !")


# =====================================
# FONCTION : DÉPART D'UNE VOITURE
# =====================================

def voiture_part(date_simulee):
    places_occupees = [
        numero for numero, occupee in parking.items()
        if occupee
    ]

    if places_occupees:
        numero = random.choice(places_occupees)
        parking[numero] = False
        print(f"🚙 Départ : place {numero} libérée")
        message = {
            "place": numero,
            "occupee": False,
            "date_simulee": date_simulee.isoformat()
        }
        
        info = client.publish("smartpark/places", json.dumps(message),qos=1)
        info.wait_for_publish()

    else:
        print("Parking vide !")


def simuler_selon_heure(date_simulee):
    heure = date_simulee.hour

    if 7 <= heure < 9:
        arrivees = 15
        departs = 2

    elif 9 <= heure < 12:
        arrivees = 8
        departs = 5

    elif 12 <= heure < 14:
        arrivees = 10
        departs = 10

    elif 14 <= heure < 17:
        arrivees = 6
        departs = 6

    elif 17 <= heure < 20:
        arrivees = 2
        departs = 15

    else:
        arrivees = 2
        departs = 2

    # Variation aléatoire du trafic
    arrivees = random.randint(max(0, arrivees - 3), arrivees + 3)
    departs = random.randint(max(0, departs - 2), departs + 2)

    print(f"\nSimulation pour {date_simulee}")
    print(f"Arrivées prévues : {arrivees}")
    print(f"Départs prévus : {departs}")

    for i in range(arrivees):
        voiture_arrive(date_simulee)
        time.sleep(DELAI)

    for i in range(departs):
        voiture_part(date_simulee)
        time.sleep(DELAI)
# =====================================
# SIMULATION DES ARRIVÉES ET DÉPARTS
# =====================================


print("\n=== SIMULATION D'UNE JOURNÉE ===")

reponse = requests.get(
    "http://127.0.0.1:8000/parking/derniere-date",
    timeout=5
)
reponse.raise_for_status()

derniere_date = reponse.json()["derniere_date"]

if derniere_date:
    date_debut = datetime.fromisoformat(derniere_date)

    if date_debut.hour != 0:
        date_debut += timedelta(days=1)

    date_debut = date_debut.replace(
        hour=7, minute=0, second=0, microsecond=0
    )
else:
    date_debut = datetime(2026, 11, 25, 7, 0)

for jour in range(NOMBRE_JOURS):

    date_jour = date_debut + timedelta(days=jour)

    print(f"\n=== JOUR {jour + 1}/{NOMBRE_JOURS} ===")

    for i in range(17):

        date_simulee = date_jour + timedelta(hours=i)

        simuler_selon_heure(date_simulee)

        places_occupees = sum(parking.values())
        places_libres = TOTAL_PLACES - places_occupees

        date_bilan = date_simulee + timedelta(hours=1)

        message_bilan = {
            "date_simulee": date_bilan.isoformat()
        }

        info = client.publish(
            "smartpark/bilan",
            json.dumps(message_bilan)
        )
        info.wait_for_publish()

        print(f"\n--- BILAN : {date_bilan} ---")
        print(f"Places occupées : {places_occupees}")
        print(f"Places libres : {places_libres}")
# =====================================
# STATISTIQUES FINALES
# =====================================

places_occupees = sum(parking.values())
places_libres = TOTAL_PLACES - places_occupees

print("\n=== RESULTAT FINAL ===")
print(f"Total : {TOTAL_PLACES}")
print(f"Places libres : {places_libres}")
print(f"Places occupées : {places_occupees}")

taux_occupation = (places_occupees / TOTAL_PLACES) * 100
print(f"Taux d'occupation : {taux_occupation:.1f}%")

client.disconnect()
client.loop_stop()
