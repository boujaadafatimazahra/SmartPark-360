import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
const API_URL = "http://127.0.0.1:8000";

// =====================================
// 1. SCÈNE, CAMÉRA ET RENDU
// =====================================

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x142329);

const camera = new THREE.PerspectiveCamera(
    45, 1, 0.1, 1000
);

camera.position.set(35, 48, 55);
camera.lookAt(0, 0, 0);

const renderer = new THREE.WebGLRenderer({
    antialias: true
});

renderer.setPixelRatio(
    Math.min(window.devicePixelRatio, 2)
);

const conteneur = document.getElementById("parking-3d");
conteneur.appendChild(renderer.domElement);

// =====================================
// 2. ÉCLAIRAGE
// =====================================

scene.add(new THREE.AmbientLight(0xffffff, 1.5));

const soleil = new THREE.DirectionalLight(0xffffff, 2);
soleil.position.set(20, 40, 20);
scene.add(soleil);

// =====================================
// 3. SOL DU PARKING
// =====================================

const sol = new THREE.Mesh(
    new THREE.PlaneGeometry(80, 55),
    new THREE.MeshStandardMaterial({
        color: 0x303d40,
        roughness: 0.9
    })
);

sol.rotation.x = -Math.PI / 2;
scene.add(sol);

// =====================================
// 4. STOCKAGE DES PLACES 3D
// =====================================

// ROUTES ET MARQUAGES DU PARKING

function creerBande(x, z, largeur, longueur, couleur, hauteur = 0.015) {
    const bande = new THREE.Mesh(
        new THREE.PlaneGeometry(largeur, longueur),
        new THREE.MeshStandardMaterial({
            color: couleur,
            roughness: 0.95,
            side: THREE.DoubleSide
        })
    );

    bande.rotation.x = -Math.PI / 2;
    bande.position.set(x, hauteur, z);
    scene.add(bande);

    return bande;
}

// 1. Routes entre les rangées
const routesZ = [-13.5, -4.5, 4.5, 13.5];

routesZ.forEach(z => {
    creerBande(0, z, 46, 3.2, 0x20282b);
});

// 2. Lignes blanches discontinues
routesZ.forEach(z => {
    for (let x = -21; x <= 21; x += 5) {
        creerBande(x, z, 2.2, 0.10, 0xf5f5f5, 0.025);
    }
});

// 3. Voies d'entrée et de sortie
creerBande(-24, 0, 4.2, 49, 0x20282b);
creerBande(24, 0, 4.2, 49, 0x20282b);

// Lignes séparant les voies
creerBande(-21.8, 0, 0.10, 49, 0xffffff, 0.025);
creerBande(21.8, 0, 0.10, 49, 0xffffff, 0.025);

// 4. Flèches directionnelles
function creerFleche(x, z, rotation = 0) {
    const groupe = new THREE.Group();

    const materiau = new THREE.MeshBasicMaterial({
        color: 0xffffff,
        side: THREE.DoubleSide
    });

    const tige = new THREE.Mesh(
        new THREE.PlaneGeometry(0.18, 1.4),
        materiau
    );
    tige.rotation.x = -Math.PI / 2;
    groupe.add(tige);

    const forme = new THREE.Shape();
    forme.moveTo(0, -1.25);
    forme.lineTo(-0.55, -0.45);
    forme.lineTo(0.55, -0.45);
    forme.closePath();

    const pointe = new THREE.Mesh(
        new THREE.ShapeGeometry(forme),
        materiau
    );
    pointe.rotation.x = -Math.PI / 2;
    groupe.add(pointe);

    groupe.rotation.y = rotation;
    groupe.position.set(x, 0.035, z);
    scene.add(groupe);
}

// Sens de circulation dans les allées
routesZ.forEach((z, index) => {
    const direction = index % 2 === 0 ? Math.PI / 2 : -Math.PI / 2;

    creerFleche(-12, z, direction);
    creerFleche(12, z, direction);
});

// Flèches d'entrée et de sortie
creerFleche(-24, -19, 0);
creerFleche(24, 19, Math.PI);

const places3D = {};

function creerPlace(numero, x, z) {
    const groupe = new THREE.Group();

    const emplacement = new THREE.Mesh(
        new THREE.PlaneGeometry(3.4, 5.5),
        new THREE.MeshStandardMaterial({
            color: 0x244a45,
            side: THREE.DoubleSide
        })
    );

    emplacement.rotation.x = -Math.PI / 2;
    emplacement.position.y = 0.02;
    groupe.add(emplacement);

    const bordure = new THREE.LineSegments(
        new THREE.EdgesGeometry(
            new THREE.PlaneGeometry(3.4, 5.5)
        ),
        new THREE.LineBasicMaterial({
            color: 0x69e0ca
        })
    );

    bordure.rotation.x = -Math.PI / 2;
    bordure.position.y = 0.04;
    groupe.add(bordure);

    groupe.position.set(x, 0, z);
    scene.add(groupe);

    places3D[numero] = {
        groupe: groupe,
        emplacement: emplacement,
        bordure: bordure,
        voiture: null,
        occupee: false
    };
}

// =====================================
// 5. CRÉATION DES 50 PLACES
// =====================================

let numero = 1;

for (let rangee = 0; rangee < 5; rangee++) {
    for (let colonne = 0; colonne < 10; colonne++) {
        const x = (colonne - 4.5) * 4.2;
        const z = (rangee - 2) * 9;

        creerPlace(numero, x, z);
        numero++;
    }
}

// =====================================
// 6. CRÉATION D'UNE VOITURE 3D
// =====================================

const loader = new GLTFLoader();
let modeleVoiture = null;

loader.load(
    "./models/voiture.glb",

    (gltf) => {
        modeleVoiture = gltf.scene;
        console.log("✅ Voiture 3D chargée !");
        actualiserParking3D();
    },

    undefined,

    (erreur) => {
        console.error("❌ Erreur de chargement :", erreur);
    }
);

function creerVoiture(numero) {
    if (!modeleVoiture) return null;

    const voiture = modeleVoiture.clone(true);
    voiture.rotation.y = Math.PI / 2;

    const boite = new THREE.Box3().setFromObject(voiture);
    const taille = boite.getSize(new THREE.Vector3());

    const facteur = Math.min(
    2.4 / taille.x,
    4.2 / taille.z
);
    voiture.scale.multiplyScalar(facteur);

    const nouvelleBoite = new THREE.Box3().setFromObject(voiture);
    const centre = nouvelleBoite.getCenter(new THREE.Vector3());

    voiture.position.x -= centre.x;
    voiture.position.z -= centre.z;
    voiture.position.y -= nouvelleBoite.min.y;

    return voiture;
}

// =====================================
// 7. METTRE À JOUR UNE PLACE
// =====================================

function mettreAJourPlace(numero, occupee) {
    const place = places3D[numero];

    if (!place) return;

    // Ne rien reconstruire si l'état n'a pas changé
    if (place.occupee === occupee && (!occupee || place.voiture)) {
    return;
}

    place.occupee = occupee;

    if (occupee) {
        // Place occupée : couleur rouge
        place.emplacement.material.color.set(0x66343d);
        place.bordure.material.color.set(0xff7185);

        // Ajouter une voiture
        if (!place.voiture) {
    const voiture = creerVoiture(numero);

    if (voiture) {
        place.groupe.add(voiture);
        place.voiture = voiture;
    }
}

    } else {
        // Place libre : couleur verte
        place.emplacement.material.color.set(0x244a45);
        place.bordure.material.color.set(0x69e0ca);

        // Retirer la voiture
        if (place.voiture) {
            place.groupe.remove(place.voiture);

            if (place.voiture) {
                place.groupe.remove(place.voiture);
                place.voiture = null;
            }
    }
}
}
// =====================================
// 8. SYNCHRONISATION AVEC FASTAPI
// =====================================

async function actualiserParking3D() {
    try {
        const reponse = await fetch(
            `${API_URL}/parking/places`
        );

        if (!reponse.ok) {
            throw new Error("Erreur de connexion FastAPI");
        }

        const places = await reponse.json();

        for (const [numero, occupee] of Object.entries(places)) {
            if (typeof occupee === "boolean") {
                mettreAJourPlace(Number(numero), occupee);
            }
        }

    } catch (erreur) {
        console.error("Erreur parking 3D :", erreur);
    }
}

actualiserParking3D();
setInterval(actualiserParking3D, 30000);
// =====================================
// 9. REDIMENSIONNEMENT
// =====================================

function redimensionner() {
    const largeur = conteneur.clientWidth;
    const hauteur = conteneur.clientHeight;

    if (!largeur || !hauteur) return;

    camera.aspect = largeur / hauteur;
    camera.updateProjectionMatrix();

    renderer.setSize(largeur, hauteur);
}

window.addEventListener("resize", redimensionner);
redimensionner();

// =====================================
// 10. ANIMATION
// =====================================

function animer() {
    requestAnimationFrame(animer);
    renderer.render(scene, camera);
}

animer();

const socket = new WebSocket("ws://127.0.0.1:8000/ws/parking");

socket.onopen = () => {
    console.log("✅ WebSocket connecté !");
};

socket.onmessage = (event) => {
    const message = JSON.parse(event.data);

    console.log("🚗 Événement reçu :", message);

    mettreAJourPlace(message.place, message.occupee);

    if (typeof message.timestamp === "number") {
        const latence = Date.now() - message.timestamp;
        console.log(`Latence : ${latence.toFixed(2)} ms`);
    }

    window.dispatchEvent(new CustomEvent("parking-change"));
};

socket.onerror = (error) => {
    console.error("Erreur WebSocket :", error);
};

socket.onclose = () => {
    console.log("WebSocket déconnecté");
};