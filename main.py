
import os
from hmac import compare_digest
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict

CHEMIN_MODELE = Path(__file__).resolve().parent / "models" / "voltcare_v2.joblib"


class FenetreBorne(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    temperature_mean: float | None
    temperature_max: float | None
    temperature_slope: float | None
    voltage_min: float | None
    voltage_max: float | None
    voltage_std: float | None
    current_mean: float | None
    current_max: float | None
    power_mean: float | None
    power_max: float | None
    energy_delta_kwh: float | None
    charging_seconds: float | None
    idle_seconds: float | None
    ambient_temperature_mean: float | None
    point_profile: str
    ecart_tension_repos_v: float


@asynccontextmanager
async def lifespan(app: FastAPI):
    cle_api = os.environ.get("VOLTCARE_API_KEY")
    if not cle_api:
        raise RuntimeError("La variable VOLTCARE_API_KEY doit être définie.")
    app.state.cle_api = cle_api
    artefact = joblib.load(CHEMIN_MODELE)
    if set(artefact["variables"]) != set(FenetreBorne.model_fields):
        raise ValueError("Le modèle chargé et le schéma de l'API ont des champs différents.")
    app.state.artefact = artefact
    yield


app = FastAPI(title="VoltCare AI Predict", lifespan=lifespan)

class PredictionResponse(BaseModel):
    score_risque: float
    alerte: bool
    seuil_alerte: int
    horizon_minutes: int
    version_modele: str

entete_cle_api = APIKeyHeader(name="X-API-Key", auto_error=False)


def verifier_cle_api(
    request: Request,
    cle_fournie: str | None = Depends(entete_cle_api),
) -> None:
    if cle_fournie is None or not compare_digest(
        cle_fournie.encode("utf-8"),
        request.app.state.cle_api.encode("utf-8"),
    ):
        raise HTTPException(
            status_code=401,
            detail="Clé API manquante ou invalide.",
            headers={"WWW-Authenticate": "APIKey"},
        )

@app.post(
    "/predict",
    response_model=PredictionResponse,
    dependencies=[Depends(verifier_cle_api)],
)
def predict(fenetre: FenetreBorne, request: Request):
    artefact = request.app.state.artefact
    valeurs = {
        nom: float("nan") if valeur is None else valeur
        for nom, valeur in fenetre.model_dump().items()
    }
    entree = pd.DataFrame([valeurs], columns=artefact["variables"])

    score = float(artefact["pipeline"].predict_proba(entree)[0, 1]) * 100
    seuil = artefact["seuil_alerte"]

    return {
        "score_risque": score,
        "alerte": score > seuil,
        "seuil_alerte": seuil,
        "horizon_minutes": artefact["horizon_minutes"],
        "version_modele": artefact["version_modele"],
    }