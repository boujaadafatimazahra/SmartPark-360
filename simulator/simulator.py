
# =====================================
# SMARTPARK 360 - SIMULATEUR IoT
# =====================================

# Importation des bibliothèques nécessaires

import random  # Génération de valeurs aléatoires
import time  # Gestion des délais entre les événements
from datetime import datetime, timedelta  # Manipulation des dates
import paho.mqtt.client as mqtt  # Communication MQTT
import json  # Conversion des données au format JSON
import requests  # Communication HTTP avec FastAPI


# =====================================
# BLOC 1 : CONNEXION AU BROKER MQTT
# =====================================

# Création du client MQTT
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

# Connexion au broker Mosquitto sur le port 1883
client.connect("localhost", 1883)

# Démarrage de la boucle réseau MQTT en arrière-plan
client.loop_start()


# =====================================
# BLOC 2 : CONFIGURATION DU SIMULATEUR
# =====================================

TOTAL_PLACES = 50

# False : mode démonstration
# True : mode entraînement du modèle IA
MODE_ENTRAINEMENT = False

# Simuler 90 jours pour l'entraînement
# ou une seule journée pour la démonstration
NOMBRE_JOURS = 90 if MODE_ENTRAINEMENT else 1

# Délai entre les tentatives d'arrivée et de départ
DELAI = 0.05 if MODE_ENTRAINEMENT else 1


# =====================================
# BLOC 3 : INITIALISATION DU PARKING
# =====================================

# Récupération de l'état actuel des places auprès de FastAPI
# pour continuer la simulation sans réinitialiser le parking
reponse = requests.get("http://127.0.0.1:8000/parking/places", timeout=5)

# Vérification de l'absence d'erreur HTTP
reponse.raise_for_status()

# Construction du dictionnaire parking
# Conversion des numéros de places en entiers
# True : place occupée
# False : place libre
parking = {
    int(numero): occupee
    for numero, occupee in reponse.json().items()
}


# =====================================
# BLOC 4 : AFFICHAGE INITIAL
# =====================================

# Affichage de l'état de chaque place avant la simulation
print("=== SMARTPARK 360 ===")

for numero, occupee in parking.items():
    if occupee:
        print(f"Place {numero} : Occupée")
    else:
        print(f"Place {numero} : Libre")


# =====================================
# BLOC 5 : ARRIVÉE D'UNE VOITURE
# =====================================

# Cette fonction simule l'arrivée d'une seule voiture
def voiture_arrive(date_simulee):

    # Récupération des numéros des places libres
    places_libres = [
        numero for numero, occupee in parking.items()
        if not occupee
    ]

    # Vérification de la disponibilité d'au moins une place
    if places_libres:

        # Sélection aléatoire d'une place libre
        numero = random.choice(places_libres)

        # Modification de son état dans le dictionnaire local
        parking[numero] = True

        print(f"🚗 Arrivée : place {numero} occupée")

        # Construction du message représentant
        # un événement de capteur IoT
        message = {
            "place": numero,
            "occupee": True,
            "date_simulee": date_simulee.isoformat()
        }

        # Conversion en JSON et publication sur le topic MQTT
        # QoS 1 : livraison au moins une fois
        info = client.publish("smartpark/places", json.dumps(message),qos=1)

        # Attente de la confirmation de publication du broker
        info.wait_for_publish()

    else:
        # Aucune arrivée possible si toutes les places sont occupées
        print("Parking complet !")


# =====================================
# BLOC 6 : DÉPART D'UNE VOITURE
# =====================================

# Cette fonction simule le départ d'une seule voiture
def voiture_part(date_simulee):

    # Récupération des numéros des places occupées
    places_occupees = [
        numero for numero, occupee in parking.items()
        if occupee
    ]

    # Vérification de la présence d'au moins une voiture
    if places_occupees:

        # Sélection aléatoire d'une place occupée
        numero = random.choice(places_occupees)

        # Libération de la place dans le dictionnaire local
        parking[numero] = False

        print(f"🚙 Départ : place {numero} libérée")

        # Construction du message IoT de départ
        message = {
            "place": numero,
            "occupee": False,
            "date_simulee": date_simulee.isoformat()
        }

        # Publication du changement d'état via MQTT
        info = client.publish("smartpark/places", json.dumps(message),qos=1)

        # Attente de la confirmation de publication
        info.wait_for_publish()

    else:
        # Aucun départ possible si le parking est vide
        print("Parking vide !")


# =====================================
# BLOC 7 : SIMULATION SELON L'HEURE
# =====================================

# Cette fonction détermine et simule le trafic
# correspondant à une heure de la journée
def simuler_selon_heure(date_simulee):

    # Extraction de l'heure à partir de la date simulée
    heure = date_simulee.hour

    # Heure de pointe du matin : beaucoup d'arrivées
    if 7 <= heure < 9:
        arrivees = 15
        departs = 2

    # Matinée : trafic modéré
    elif 9 <= heure < 12:
        arrivees = 8
        departs = 5

    # Pause déjeuner : trafic équilibré
    elif 12 <= heure < 14:
        arrivees = 10
        departs = 10

    # Après-midi : trafic équilibré
    elif 14 <= heure < 17:
        arrivees = 6
        departs = 6

    # Fin de journée : beaucoup de départs
    elif 17 <= heure < 20:
        arrivees = 2
        departs = 15

    # Soirée : faible trafic
    else:
        arrivees = 2
        departs = 2

    # Variation aléatoire pour rendre le trafic plus réaliste
    # Arrivées : variation de plus ou moins 3
    # Départs : variation de plus ou moins 2
    # max(0, ...) empêche les valeurs négatives
    arrivees = random.randint(max(0, arrivees - 3), arrivees + 3)
    departs = random.randint(max(0, departs - 2), departs + 2)

    # Affichage du trafic prévu pour cette heure
    print(f"\nSimulation pour {date_simulee}")
    print(f"Arrivées prévues : {arrivees}")
    print(f"Départs prévus : {departs}")

    # Simulation des arrivées, une voiture à la fois
    for i in range(arrivees):
        voiture_arrive(date_simulee)
        time.sleep(DELAI)

    # Simulation des départs, une voiture à la fois
    for i in range(departs):
        voiture_part(date_simulee)
        time.sleep(DELAI)


# =====================================
# BLOC 8 : GESTION DES DATES SIMULÉES
# =====================================

print("\n=== SIMULATION D'UNE JOURNÉE ===")

# Demander au backend la dernière date enregistrée
# dans l'historique pour continuer la simulation
reponse = requests.get(
    "http://127.0.0.1:8000/parking/derniere-date",
    timeout=5
)

reponse.raise_for_status()

# Extraction de la dernière date depuis la réponse JSON
derniere_date = reponse.json()["derniere_date"]

# Si un historique existe déjà
if derniere_date:

    # Conversion du texte en objet datetime
    date_debut = datetime.fromisoformat(derniere_date)

    # Si la dernière date n'est pas à minuit,
    # passer au jour suivant.
    # À minuit, nous sommes déjà dans le jour suivant
    if date_debut.hour != 0:
        date_debut += timedelta(days=1)

    # Fixer le début de la nouvelle journée à 7h
    date_debut = date_debut.replace(
        hour=7, minute=0, second=0, microsecond=0
    )

else:
    # Date initiale utilisée lors du premier lancement
    date_debut = datetime(2026, 11, 25, 7, 0)


# =====================================
# BLOC 9 : MOTEUR PRINCIPAL
# =====================================

# Boucle externe : parcourir les journées à simuler
for jour in range(NOMBRE_JOURS):

    # Calcul de la date de la journée actuelle
    date_jour = date_debut + timedelta(days=jour)

    print(f"\n=== JOUR {jour + 1}/{NOMBRE_JOURS} ===")

    # Boucle interne : simuler les 17 heures de 7h à 23h
    for i in range(17):

        # Calcul de la date et de l'heure simulées
        date_simulee = date_jour + timedelta(hours=i)

        # Exécution des arrivées et départs de cette heure
        simuler_selon_heure(date_simulee)

        # Calcul de l'état du parking après cette heure
        # sum() compte les valeurs True comme 1
        places_occupees = sum(parking.values())
        places_libres = TOTAL_PLACES - places_occupees

        # Le bilan correspond à la fin de l'heure simulée
        # Exemple : simulation de 7h, bilan à 8h
        date_bilan = date_simulee + timedelta(hours=1)

        # Construction du message de bilan horaire
        message_bilan = {
            "date_simulee": date_bilan.isoformat()
        }

        # Informer le backend que l'heure est terminée
        # Le backend constitue et enregistre le bilan
        # dans l'historique PostgreSQL
        info = client.publish(
            "smartpark/bilan",
            json.dumps(message_bilan)
        )

        # Attente de la fin de la publication
        info.wait_for_publish()

        # Affichage local du bilan horaire
        print(f"\n--- BILAN : {date_bilan} ---")
        print(f"Places occupées : {places_occupees}")
        print(f"Places libres : {places_libres}")


# =====================================
# BLOC 10 : STATISTIQUES FINALES
# =====================================

# Calcul de l'état final après toutes les journées simulées
places_occupees = sum(parking.values())
places_libres = TOTAL_PLACES - places_occupees

print("\n=== RESULTAT FINAL ===")
print(f"Total : {TOTAL_PLACES}")
print(f"Places libres : {places_libres}")
print(f"Places occupées : {places_occupees}")

# Calcul du pourcentage d'occupation du parking
taux_occupation = (places_occupees / TOTAL_PLACES) * 100

# Affichage avec un seul chiffre après la virgule
print(f"Taux d'occupation : {taux_occupation:.1f}%")


# =====================================
# BLOC 11 : FERMETURE DE LA CONNEXION
# =====================================

# Déconnexion du client MQTT
client.disconnect()

# Arrêt de la boucle réseau en arrière-plan
client.loop_stop()
