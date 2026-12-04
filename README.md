# SmartPark 360 — IoT & Cloud

## Présentation du projet

SmartPark 360 est un système intelligent de gestion de parking combinant l'Internet des objets (IoT), la visualisation en temps réel et l'intelligence artificielle.

Le système simule un parking de 50 places, surveille leur disponibilité et prédit le nombre de places occupées pour l'heure suivante.

## Fonctionnalités

- Simulation réaliste des arrivées et des départs.
- Communication IoT via MQTT.
- Visualisation interactive du parking en 3D.
- Actualisation en temps réel via WebSocket.
- Carte interactive Leaflet et OpenStreetMap.
- Stockage des événements et des données historiques.
- Prédiction d'occupation avec Random Forest.
- Comparaison des prédictions avec les valeurs réelles.
- Supervision des données IoT avec Grafana.
- Tests automatisés de l'API.

## Technologies utilisées

| Composant | Technologie |
|---|---|
| Simulation | Python |
| Communication IoT | MQTT, Mosquitto |
| Backend | FastAPI |
| Base de données | PostgreSQL |
| Frontend | HTML, CSS, JavaScript |
| Visualisation 3D | Three.js |
| Cartographie | Leaflet, OpenStreetMap |
| Intelligence artificielle | Scikit-learn, Random Forest |
| Traitement des flux IoT | Node-RED |
| Base temporelle | InfluxDB |
| Supervision | Grafana |
| Conteneurisation | Docker Compose |
| Tests | Pytest |

## Architecture du projet

Le simulateur Python publie les événements des capteurs sur le broker MQTT Mosquitto.

FastAPI reçoit ces événements, actualise l'état du parking, enregistre les données dans PostgreSQL et communique avec le dashboard via WebSocket.

En parallèle, Node-RED reçoit les événements MQTT et les transmet à InfluxDB pour leur visualisation dans Grafana.

Les données historiques de PostgreSQL permettent d'entraîner le modèle Random Forest et de produire des prédictions d'occupation.

## Installation

Prérequis :

- Python 3.12
- Docker Desktop
- Git

Installer les dépendances Python :

`python -m pip install -r requirements.txt`

Créer un fichier `.env` à partir de `.env.example` et renseigner les paramètres de configuration.

## Démarrage du projet

Exécuter chaque commande dans un terminal distinct, depuis la racine du projet.

**1. Démarrer les services Docker**

`docker compose --env-file .env -f docker/compose.yaml up -d`

**2. Démarrer le backend**

`python -m uvicorn backend.main:app --reload`

**3. Démarrer le frontend**

`python -m http.server 5500 --directory frontend`

**4. Lancer le simulateur**

`python simulator/simulator.py`

## Interfaces accessibles

| Interface | Adresse |
|---|---|
| Dashboard SmartPark 360 | http://127.0.0.1:5500 |
| API FastAPI | http://127.0.0.1:8000 |
| Documentation Swagger | http://127.0.0.1:8000/docs |
| Node-RED | http://localhost:1880 |
| InfluxDB | http://localhost:8086 |
| Grafana | http://localhost:3000 |

## Tests et performances

Exécuter les tests automatisés :

`python -m pytest -v`

Résultats obtenus :

- 10 tests automatisés réussis sur 10.
- 21 mesures de latence consécutives inférieures à une seconde après optimisation.
- Latence minimale observée : 27,11 ms.
- Latence maximale observée sur cet échantillon : 883,49 ms.

## Contexte académique

Projet réalisé dans le cadre du module IoT & Cloud — M6.

ENSA Marrakech — Génie Informatique.