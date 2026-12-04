import pandas as pd
from sklearn.ensemble import RandomForestRegressor
import psycopg
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score
import joblib
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

def charger_donnees():
    with psycopg.connect(
        host="localhost",
        port=5433,
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD")
    ) as connexion:

        with connexion.cursor() as curseur:
            curseur.execute("""
                SELECT date_simulee, occupation_totale,
                       arrivees, departs
                FROM historique_horaire
                ORDER BY date_simulee
            """)

            lignes = curseur.fetchall()

    df = pd.DataFrame(
        lignes,
        columns=[
            "date_simulee",
            "occupation_totale",
            "arrivees",
            "departs"
        ]
    )

    return df


df = charger_donnees()

df["date_simulee"] = pd.to_datetime(df["date_simulee"])

df["heure"] = df["date_simulee"].dt.hour

df["occupation_precedente"] = df["occupation_totale"].shift(1)
df["date_precedente"] = df["date_simulee"].shift(1)

df["anomalie"] = (
    (df["date_simulee"] - df["date_precedente"] == pd.Timedelta(hours=1))
    &
    (df["occupation_totale"] !=
     df["occupation_precedente"] + df["arrivees"] - df["departs"])
)

df["occupation_future"] = df["occupation_totale"].shift(-1)
df["date_future"] = df["date_simulee"].shift(-1)

df["anomalie_future"] = df["anomalie"].shift(-1, fill_value=False)

df = df[
    (df["date_future"] - df["date_simulee"] == pd.Timedelta(hours=1))
    & (~df["anomalie"])
    & (~df["anomalie_future"])
].copy()

print(df.head())
print(df.shape)
X = df[[
    "heure",
    "occupation_totale",
    "arrivees",
    "departs"
]]

y = df["occupation_future"]
separation = int(len(df) * 0.8)

X_train = X.iloc[:separation]
X_test = X.iloc[separation:]

y_train = y.iloc[:separation]
y_test = y.iloc[separation:]
modele = RandomForestRegressor(
    n_estimators=100,
    random_state=42
)

modele.fit(X_train, y_train)

print("Entraînement terminé !")

predictions = modele.predict(X_test)

print(predictions[:10])
mae = mean_absolute_error(y_test, predictions)
rmse = mean_squared_error(y_test, predictions) ** 0.5
r2 = r2_score(y_test, predictions)

print(f"MAE : {mae:.2f}")
print(f"RMSE : {rmse:.2f}")
print(f"R² : {r2:.4f}")
predictions_baseline = X_test["occupation_totale"]

mae_baseline = mean_absolute_error(
    y_test, predictions_baseline
)

print(f"MAE sans IA : {mae_baseline:.2f}")
print(f"MAE avec IA : {mae:.2f}")
chemin_modele = Path(__file__).parent / "modele_parking.joblib"

joblib.dump(modele, chemin_modele)

print("Modèle sauvegardé avec succès !")