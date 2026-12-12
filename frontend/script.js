
const API_URL = "http://127.0.0.1:8000";

// Couleurs des graphiques adaptées au thème sombre
Chart.defaults.color = "#a8bec5";
Chart.defaults.borderColor = "rgba(140, 166, 174, 0.15)";
Chart.defaults.font.family = "Inter, Arial, sans-serif";

// =====================================
// 1. ACTUALISATION DU TABLEAU DE BORD
// =====================================

async function actualiserDashboard() {
    try {
        const reponse = await fetch(`${API_URL}/parking`);

        if (!reponse.ok) {
            throw new Error("Erreur de communication avec FastAPI");
        }

        const donnees = await reponse.json();

        document.getElementById("total").textContent =
            donnees.total_places;

        document.getElementById("libres").textContent =
            donnees.places_libres;

        document.getElementById("occupees").textContent =
            donnees.places_occupees;

        // Calcul du taux d'occupation
        const taux = donnees.total_places > 0
            ? (donnees.places_occupees / donnees.total_places) * 100
            : 0;

        // Alerte si le parking est occupé à 80 % ou plus
        const alerte = document.getElementById("alerte-parking");

        if (alerte) {
            alerte.hidden = taux < 80;

            if (taux >= 80) {
                alerte.textContent =
                    `⚠️ Parking presque complet : ${taux.toFixed(1)} % d'occupation`;
            }
        }

        console.log("Tableau de bord actualisé :", donnees);

    } catch (erreur) {
        console.error("Erreur :", erreur);
    }
}

actualiserDashboard();


// =====================================
// 2. ACTUALISATION DES 50 PLACES
// =====================================

async function actualiserPlaces() {
    try {
        const reponse = await fetch(`${API_URL}/parking/places`);

        if (!reponse.ok) {
            throw new Error("Erreur API");
        }

        const places = await reponse.json();
        const grille = document.getElementById("parking-grid");

        const listePlaces = Object.entries(places);

        // Création visuelle d'une place
        const creerPlace = ([numero, occupee]) => `
            <div class="place ${occupee ? "occupee" : "libre"}"
                 title="Place ${numero} : ${occupee ? "Occupée" : "Libre"}">
                ${occupee ? "🚗" : "🅿️"}
                <div>${numero}</div>
            </div>
        `;

        // Calcul du nombre de places occupées par zone
        function statistiquesZone(placesZone) {
            const occupees = placesZone.filter(
                ([numero, occupee]) => occupee
            ).length;

            return `${occupees}/${placesZone.length} occupées`;
        }

        // Barre de progression pour chaque zone
        function barreZone(placesZone) {
            const occupees = placesZone.filter(
                ([numero, occupee]) => occupee
            ).length;

            const pourcentage = placesZone.length > 0
                ? (occupees / placesZone.length) * 100
                : 0;

            return `
                <div class="zone-progress">
                    <div class="zone-progress-fill"
                         style="width: ${pourcentage}%">
                    </div>
                </div>
            `;
        }

        // Affichage du parking avec les trois zones
        grille.innerHTML = `
            <div class="zone-title">
                ZONE A — ${statistiquesZone(listePlaces.slice(0, 20))}
            </div>

            ${barreZone(listePlaces.slice(0, 20))}

            ${listePlaces.slice(0, 20).map(creerPlace).join("")}

            <div class="allee">
                <span>ENTRÉE →</span>
                <span>ALLÉE DE CIRCULATION</span>
                <span>→ SORTIE</span>
            </div>

            <div class="zone-title">
                ZONE B — ${statistiquesZone(listePlaces.slice(20, 35))}
            </div>

            ${barreZone(listePlaces.slice(20, 35))}

            ${listePlaces.slice(20, 35).map(creerPlace).join("")}

            <div class="zone-title">
                ZONE C — ${statistiquesZone(listePlaces.slice(35, 50))}
            </div>

            ${barreZone(listePlaces.slice(35, 50))}

            ${listePlaces.slice(35, 50).map(creerPlace).join("")}
        `;

    } catch (erreur) {
        console.error("Erreur parking :", erreur);
    }
}

actualiserPlaces();


// =====================================
// 3. GRAPHIQUE EN TEMPS RÉEL
// =====================================

const contexte = document.getElementById("occupationChart");

const graphique = new Chart(contexte, {
    type: "line",
    data: {
        labels: [],
        datasets: [{
            label: "Places occupées",
            data: [],
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.15)",
            fill: true,
            tension: 0.4
        }]
    },
    options: {
        responsive: true,

        plugins: {
            legend: {
                labels: {
                    color: "#c4d6dc",
                    font: {
                        size: 11
                    }
                }
            }
        },

        scales: {
            x: {
                ticks: {
                    color: "#a8bec5",
                    maxTicksLimit: 6
                },
                grid: {
                    color: "rgba(140, 166, 174, 0.10)"
                }
            },

            y: {
                min: 0,
                max: 50,

                ticks: {
                    color: "#a8bec5",
                    stepSize: 10
                },

                grid: {
                    color: "rgba(140, 166, 174, 0.15)"
                }
            }
        }
    }
});

async function actualiserGraphique() {
    try {
        const reponse = await fetch(`${API_URL}/parking`);

        if (!reponse.ok) throw new Error("Erreur API");

        const donnees = await reponse.json();

        graphique.data.labels.push(
            new Date().toLocaleTimeString("fr-FR")
        );

        graphique.data.datasets[0].data.push(
            donnees.places_occupees
        );

        // Garder uniquement les 20 dernières mesures
        if (graphique.data.labels.length > 20) {
            graphique.data.labels.shift();
            graphique.data.datasets[0].data.shift();
        }

        graphique.update("none");

    } catch (erreur) {
        console.error("Erreur graphique :", erreur);
    }
}

actualiserGraphique();


// =====================================
// 4. SURVEILLANCE DU BACKEND
// =====================================

async function verifierConnexion() {
    const indicateur = document.getElementById("status-indicator");
    const texte = document.getElementById("status-text");

    try {
        const reponse = await fetch(`${API_URL}/parking`);

        if (!reponse.ok) {
            throw new Error("Backend indisponible");
        }

        indicateur.className = "status-dot online";
        texte.textContent = "Système connecté";

    } catch (erreur) {
        indicateur.className = "status-dot offline";
        texte.textContent = "Connexion au serveur perdue";
    }
}

verifierConnexion();


// =====================================
// 5. HISTORIQUE DES ARRIVÉES ET DÉPARTS
// =====================================

async function actualiserEvenements() {
    try {
        const reponse = await fetch(`${API_URL}/parking/evenements`);

        if (!reponse.ok) {
            throw new Error("Erreur de récupération des événements");
        }

        const evenements = await reponse.json();
        const liste = document.getElementById("liste-evenements");

        liste.innerHTML = evenements.map(evenement => {
            const arrivee = evenement.type === "arrivee";
            const heure = new Date(evenement.date).toLocaleString("fr-FR");

            return `
                <div class="evenement">
                    <span class="evenement-icon">
                        ${arrivee ? "🚗" : "🚙"}
                    </span>

                    <div class="evenement-info">
                        <strong>
                            ${arrivee ? "Arrivée" : "Départ"}
                            — Place ${evenement.place}
                        </strong>
                        <small>${heure}</small>
                    </div>

                    <span class="evenement-badge ${arrivee ? "arrivee" : "depart"}">
                        ${arrivee ? "Occupée" : "Libre"}
                    </span>
                </div>
            `;
        }).join("");

        if (evenements.length === 0) {
            liste.textContent = "Aucun événement enregistré.";
        }

    } catch (erreur) {
        console.error("Erreur historique :", erreur);
    }
}

actualiserEvenements();

let actualisationEnCours = false;

window.addEventListener("parking-change", async () => {
    if (actualisationEnCours) return;

    actualisationEnCours = true;

    try {
        await Promise.all([
            actualiserDashboard(),
            actualiserGraphique(),
            actualiserEvenements()
        ]);
    } finally {
        actualisationEnCours = false;
    }
});

setInterval(() => {
    actualiserDashboard();
    actualiserPlaces();
    actualiserGraphique();
    actualiserEvenements();
}, 30000);


// =====================================
// 6. LOCALISATION DU PARKING
// =====================================

const carte = L.map("carte-parking").setView([31.63, -8.01], 15);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19
}).addTo(carte);

const marqueur = L.marker([31.63, -8.01]).addTo(carte);

async function actualiserMarqueur() {
    try {
        const reponse = await fetch(`${API_URL}/parking`);
        const donnees = await reponse.json();

        marqueur.bindPopup(`
            <strong>SmartPark 360</strong><br>
            🟢 Places libres : ${donnees.places_libres}<br>
            🔴 Places occupées : ${donnees.places_occupees}<br>
            Capacité totale : ${donnees.total_places} places
        `);

    } catch (erreur) {
        console.error("Erreur carte :", erreur);
    }
}

actualiserMarqueur();

window.addEventListener("parking-change", actualiserMarqueur);


// =====================================
// 7. PRÉVISION D'OCCUPATION
// =====================================

async function chargerPrediction() {
    try {
        const reponse = await fetch(
            "http://127.0.0.1:8000/parking/prediction"
        );

        if (!reponse.ok) {
            throw new Error("Erreur API");
        }

        const data = await reponse.json();

        if (!data.prediction_disponible) {
            reinitialiserPrediction();

            document.getElementById("ai-message").textContent =
                data.message;

            return;
        }

        document.getElementById("ai-current").textContent =
            data.occupation_actuelle + " / 50";

        document.getElementById("ai-predicted").textContent =
            data.occupation_predite + " / 50";

        document.getElementById("ai-free").textContent =
            data.places_libres_predites;

        document.getElementById("ai-rate").textContent =
            Math.round(data.taux_occupation_predit) + " %";

        document.getElementById("ai-message").textContent =
            "Prévision pour le " +
            new Date(data.date_prediction).toLocaleString("fr-FR");

    } catch (erreur) {
        reinitialiserPrediction();

        document.getElementById("ai-message").textContent =
            "Prévision temporairement indisponible";
    }
}

function reinitialiserPrediction() {
    ["ai-current", "ai-predicted", "ai-free", "ai-rate"]
        .forEach(id => {
            document.getElementById(id).textContent = "--";
        });
}

chargerPrediction();

setInterval(chargerPrediction, 5000);


// =====================================
// 8. SUIVI DES PRÉVISIONS
// =====================================

let graphiqueIA = null;

async function chargerComparaisonIA() {
    try {
        const reponse = await fetch(
            "http://127.0.0.1:8000/parking/predictions/historique"
        );

        if (!reponse.ok) {
            throw new Error("Erreur API");
        }

        const data = await reponse.json();

        if (data.length === 0) return;

        const labels = data.map(
            item => item.date.slice(5, 16).replace("T", " ")
        );

        const predictions = data.map(item => item.prediction);
        const valeursReelles = data.map(item => item.reelle);

        const mae = data.reduce(
            (somme, item) => somme + item.erreur, 0
        ) / data.length;

        document.getElementById("ai-mae").textContent =
            "Écart moyen de prévision : " +
            mae.toFixed(2).replace(".", ",") + " places";

        if (graphiqueIA) {
            graphiqueIA.data.labels = labels;
            graphiqueIA.data.datasets[0].data = valeursReelles;
            graphiqueIA.data.datasets[1].data = predictions;
            graphiqueIA.update("none");
            return;
        }

        graphiqueIA = new Chart(
            document.getElementById("aiComparisonChart"),
            {
                type: "line",

                data: {
                    labels: labels,

                    datasets: [
                        {
                            label: "Occupation réelle",
                            data: valeursReelles,
                            borderColor: "#2dd4bf",
                            tension: 0.3
                        },
                        {
                            label: "Occupation prévue",
                            data: predictions,
                            borderColor: "#fbbf24",
                            borderDash: [6, 4],
                            tension: 0.3
                        }
                    ]
                },

                options: {
                    responsive: true,

                    plugins: {
                        legend: {
                            labels: {
                                color: "#c4d6dc",
                                font: {
                                    size: 10
                                },
                                boxWidth: 20
                            }
                        }
                    },

                    scales: {
                        x: {
                            ticks: {
                                color: "#a8bec5",
                                maxTicksLimit: 6,
                                font: {
                                    size: 10
                                }
                            },

                            grid: {
                                color: "rgba(140, 166, 174, 0.10)"
                            }
                        },

                        y: {
                            min: 0,
                            max: 50,

                            ticks: {
                                color: "#a8bec5",
                                stepSize: 10
                            },

                            grid: {
                                color: "rgba(140, 166, 174, 0.15)"
                            }
                        }
                    }
                }
            }
        );

    } catch (erreur) {
        console.error("Erreur graphique des prévisions :", erreur);
    }
}

chargerComparaisonIA();

setInterval(chargerComparaisonIA, 5000);
