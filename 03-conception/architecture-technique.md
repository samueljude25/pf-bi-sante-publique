# Architecture technique — Dashboard BI Santé Publique

## Vue d'ensemble

```
[Sources sanitaires]         [Intégration]        [Stockage]       [Visualisation]
DHIS2 (API REST)     ──────► Python          ──►  PostgreSQL  ──►  Power BI
SQL Server (patients) ──────► Power Query     ──►  (base BI)   ──►  Service + Mobile
Excel (stocks/RH)    ──────► Scripts Python  ──►              ──►  Alertes email
API météo (ANAC)     ──────────────────────────────────────────►
```

## Connexion DHIS2

DHIS2 expose une API REST complète. Exemple de collecte d'indicateurs :

```python
import requests
import pandas as pd

DHIS2_URL = "https://dhis2.sante-congo.cg/api"
AUTH = ("admin", "district")

def get_indicateurs_dhis2(ou_level: int = 3, periode: str = "LAST_12_MONTHS"):
    """Récupère les indicateurs depuis DHIS2."""
    params = {
        "dimension": [
            "dx:fbfJHSPpUQD;cYeuwXTCPkU",  # Codes indicateurs paludisme
            f"pe:{periode}",
            f"ou:LEVEL-{ou_level}"
        ],
        "displayProperty": "SHORTNAME",
        "outputIdScheme": "NAME"
    }
    r = requests.get(f"{DHIS2_URL}/analytics", params=params, auth=AUTH)
    r.raise_for_status()
    data = r.json()

    rows = data["rows"]
    headers = [h["name"] for h in data["headers"]]
    return pd.DataFrame(rows, columns=headers)
```

## Prévisions avec Prophet

```python
from prophet import Prophet
import pandas as pd

def prevoir_consultations(df_historique: pd.DataFrame, horizon_jours: int = 30):
    """Prévision de la charge de consultations à J+horizon."""
    df_prophet = df_historique[["date", "nb_consultations"]].rename(
        columns={"date": "ds", "nb_consultations": "y"}
    )

    model = Prophet(
        seasonality_mode="multiplicative",
        weekly_seasonality=True,
        yearly_seasonality=True,
        changepoint_prior_scale=0.05
    )

    # Ajout de la saisonnalité liée aux pluies (paludisme)
    model.add_seasonality(
        name="saison_pluies",
        period=365.25,
        fourier_order=5
    )

    model.fit(df_prophet)

    future = model.make_future_dataframe(periods=horizon_jours)
    forecast = model.predict(future)

    return forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(horizon_jours)
```

## Alertes épidémiques

```python
def detecter_alerte_epidemique(df_semaine: pd.DataFrame, maladie: str):
    """Détecte un pic épidémique par comparaison avec la moyenne historique."""
    cas_actuels = df_semaine[df_semaine["maladie"] == maladie]["cas"].sum()
    moyenne_historique = df_semaine[df_semaine["maladie"] == maladie]["cas_moy_hist"].mean()
    seuil_alerte = moyenne_historique * 1.5  # +50% de la moyenne = alerte

    if cas_actuels >= seuil_alerte:
        return {
            "alerte": True,
            "maladie": maladie,
            "cas_actuels": cas_actuels,
            "seuil": seuil_alerte,
            "niveau": "CRITIQUE" if cas_actuels >= moyenne_historique * 2 else "VIGILANCE"
        }
    return {"alerte": False}
```

## Modèle de données Power BI

```
DIM_Dates ─────────────────────────────────────────────────────┐
DIM_Services ──────────────────────────────────────────────────┤
DIM_Diagnostics ─────────────────────────────── FAIT_Consultations
DIM_Geographie ─────────────────────────────────────────────────┘
                                            FAIT_Hospitalisations
                                            FAIT_Stocks_Medicaments
                                            FAIT_Previsions_Prophet
```
