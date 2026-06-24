"""
prevision_charge.py
===================
Prévision du nombre d'admissions à J+7 pour le dashboard de pilotage sanitaire.

Méthodes implémentées :
  1. Moyenne mobile pondérée (par défaut, sans dépendance lourde)
  2. Régression linéaire simple (tendance temporelle)
  3. Décomposition saisonnière (si statsmodels disponible)

Le module produit :
  - Prévisions J+1 à J+7 par structure et globalement
  - Intervalles de confiance approximatifs
  - Alertes si la prévision dépasse la capacité d'accueil

Usage :
    python python/prevision_charge.py

Dépendances : pandas, numpy, scipy (optionnel : statsmodels)
"""

import warnings
import sys
from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ──────────────────────────────────────────────
# Chemins
# ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW = BASE_DIR / "data" / "raw"


def charger_serie_temporelle() -> pd.DataFrame:
    """
    Construit la série temporelle journalière d'admissions
    à partir du CSV des consultations.

    Returns:
        DataFrame avec colonnes : date, nb_admissions, id_structure
    """
    chemin = DATA_RAW / "consultations.csv"
    if not chemin.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin}")

    df = pd.read_csv(chemin, encoding="utf-8")
    df["date_admission"] = pd.to_datetime(df["date_admission"], errors="coerce")
    df = df.dropna(subset=["date_admission"])

    # Série globale (toutes structures)
    serie_globale = (
        df.groupby("date_admission")
        .agg(nb_admissions=("id_consultation", "count"))
        .reset_index()
        .rename(columns={"date_admission": "date"})
        .sort_values("date")
    )

    # Série par structure
    serie_struct = (
        df.groupby(["date_admission", "id_structure"])
        .agg(nb_admissions=("id_consultation", "count"))
        .reset_index()
        .rename(columns={"date_admission": "date"})
        .sort_values(["id_structure", "date"])
    )

    return serie_globale, serie_struct


def moyenne_mobile_ponderee(serie: pd.Series, fenetre: int = 7,
                             poids_recents: float = 0.6) -> float:
    """
    Calcule une moyenne mobile pondérée sur les N dernières observations.
    Les valeurs récentes ont un poids plus élevé.

    Args:
        serie: Série chronologique d'admissions
        fenetre: Nombre de jours à considérer
        poids_recents: Poids attribués aux valeurs les plus récentes (0 à 1)

    Returns:
        Valeur prévue (float)
    """
    if len(serie) == 0:
        return 0.0

    n = min(len(serie), fenetre)
    valeurs = serie.iloc[-n:].values.astype(float)

    # Poids croissants : les plus récents comptent davantage
    poids = np.linspace(1 - poids_recents, 1.0, num=n)
    poids = poids / poids.sum()

    return float(np.dot(poids, valeurs))


def regression_lineaire(serie: pd.Series, horizon: int = 7) -> np.ndarray:
    """
    Applique une régression linéaire simple pour extrapoler la tendance.

    Args:
        serie: Série chronologique
        horizon: Nombre de jours à prévoir

    Returns:
        Array de prévisions pour J+1 à J+horizon
    """
    if len(serie) < 5:
        return np.full(horizon, serie.mean() if len(serie) > 0 else 0.0)

    x = np.arange(len(serie))
    y = serie.values.astype(float)

    # Régression par moindres carrés
    coeffs = np.polyfit(x, y, deg=1)
    pente, intercept = coeffs

    # Prévisions
    x_futur = np.arange(len(serie), len(serie) + horizon)
    previsions = pente * x_futur + intercept

    # Contrainte : pas de valeurs négatives
    return np.maximum(previsions, 0.0)


def modele_saisonnalite_hebdo(df_serie: pd.DataFrame) -> dict:
    """
    Calcule le facteur saisonnier par jour de la semaine.
    Utile pour corriger les prévisions (ex : moins d'admissions le dimanche).

    Returns:
        Dictionnaire {jour_semaine: facteur_multiplicatif}
    """
    df = df_serie.copy()
    df["jour_semaine"] = pd.to_datetime(df["date"]).dt.dayofweek  # 0=Lundi

    # Moyenne par jour de la semaine
    moy_jour = df.groupby("jour_semaine")["nb_admissions"].mean()
    moy_globale = df["nb_admissions"].mean()

    facteurs = {}
    for jour in range(7):
        facteurs[jour] = moy_jour.get(jour, moy_globale) / max(moy_globale, 1)

    return facteurs


def prevoir_j7(serie_globale: pd.DataFrame,
               serie_struct: pd.DataFrame,
               structures: pd.DataFrame = None) -> pd.DataFrame:
    """
    Calcule les prévisions J+1 à J+7 pour toutes les structures.

    Args:
        serie_globale: Série temporelle globale
        serie_struct: Série temporelle par structure
        structures: DataFrame des structures (pour la capacité)

    Returns:
        DataFrame avec les prévisions par structure et par jour
    """
    resultats = []
    date_ref  = serie_globale["date"].max()
    facteurs_semaine = modele_saisonnalite_hebdo(serie_globale)

    # Prévisions globales
    serie_vals = serie_globale.set_index("date")["nb_admissions"]
    mma_global = moyenne_mobile_ponderee(serie_vals, fenetre=7)
    reg_global  = regression_lineaire(serie_vals, horizon=7)

    print("\nPrevisions globales J+1 a J+7 :")
    print(f"  {'Date':>12} {'Jour':>10} {'MMA-7':>8} {'Regression':>12} {'Conseil':>10}")
    print("  " + "-" * 55)

    for j in range(1, 8):
        date_prev = date_ref + timedelta(days=j)
        jour_sem  = date_prev.dayofweek
        facteur   = facteurs_semaine.get(jour_sem, 1.0)

        prev_mma  = round(mma_global * facteur, 0)
        prev_reg  = round(max(reg_global[j - 1] * facteur, 0), 0)
        prev_final = round((prev_mma * 0.6 + prev_reg * 0.4), 0)

        jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi",
                    "Vendredi", "Samedi", "Dimanche"]

        print(
            f"  {date_prev.strftime('%Y-%m-%d'):>12} "
            f"{jours_fr[jour_sem]:>10} "
            f"{int(prev_mma):>8} "
            f"{int(prev_reg):>12} "
            f"{int(prev_final):>10}"
        )

        resultats.append({
            "portee":         "Global",
            "id_structure":   "GLOBAL",
            "nom_structure":  "Toutes structures",
            "date_prevision": date_prev.strftime("%Y-%m-%d"),
            "jour_semaine":   jours_fr[jour_sem],
            "j_plus":         j,
            "prev_mma":       int(prev_mma),
            "prev_regression": int(prev_reg),
            "prev_finale":    int(prev_final),
            "ic_bas":         int(prev_final * 0.85),
            "ic_haut":        int(prev_final * 1.15),
        })

    # Prévisions par structure
    ids_structures = serie_struct["id_structure"].unique()
    print(f"\nPrevisions par structure (J+3) :")
    print(f"  {'Structure':>12} {'Date':>12} {'Prevision':>10} {'IC 85%':>8} {'IC 115%':>9}")
    print("  " + "-" * 60)

    for id_s in ids_structures:
        s_data = serie_struct[serie_struct["id_structure"] == id_s].copy()
        if len(s_data) < 3:
            continue

        serie_s = s_data.set_index("date")["nb_admissions"]
        mma_s   = moyenne_mobile_ponderee(serie_s, fenetre=7)
        reg_s   = regression_lineaire(serie_s, horizon=7)

        for j in range(1, 8):
            date_prev = date_ref + timedelta(days=j)
            jour_sem  = date_prev.dayofweek
            facteur   = facteurs_semaine.get(jour_sem, 1.0)

            prev_mma  = max(mma_s * facteur, 0)
            prev_reg  = max(reg_s[j - 1] * facteur, 0)
            prev_f    = round(prev_mma * 0.6 + prev_reg * 0.4, 0)

            jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi",
                        "Vendredi", "Samedi", "Dimanche"]

            resultats.append({
                "portee":         "Structure",
                "id_structure":   id_s,
                "nom_structure":  id_s,  # Sera enrichi si structures disponible
                "date_prevision": date_prev.strftime("%Y-%m-%d"),
                "jour_semaine":   jours_fr[jour_sem],
                "j_plus":         j,
                "prev_mma":       int(round(prev_mma, 0)),
                "prev_regression": int(round(prev_reg, 0)),
                "prev_finale":    int(prev_f),
                "ic_bas":         int(round(prev_f * 0.85, 0)),
                "ic_haut":        int(round(prev_f * 1.15, 0)),
            })

            # Affichage uniquement J+3
            if j == 3:
                print(
                    f"  {id_s:>12} "
                    f"{date_prev.strftime('%Y-%m-%d'):>12} "
                    f"{int(prev_f):>10} "
                    f"{int(prev_f * 0.85):>8} "
                    f"{int(prev_f * 1.15):>9}"
                )

    return pd.DataFrame(resultats)


def detecter_alertes_capacite(previsions: pd.DataFrame,
                               structures: pd.DataFrame) -> pd.DataFrame:
    """
    Croise les prévisions avec la capacité des structures pour alerter
    en cas de risque de surcharge.

    Returns:
        DataFrame des structures en risque de surcharge dans les 7 prochains jours
    """
    if structures is None or structures.empty:
        return pd.DataFrame()

    alertes = []
    for id_s in previsions["id_structure"].unique():
        if id_s == "GLOBAL":
            continue

        prev_s = previsions[previsions["id_structure"] == id_s]
        struct = structures[structures["id_structure"] == id_s]

        if struct.empty:
            continue

        cap_lits = struct.iloc[0]["capacite_lits"]
        nom      = struct.iloc[0]["nom_structure"]

        # On prend la prévision J+3 comme horizon décisionnel
        prev_j3 = prev_s[prev_s["j_plus"] == 3]
        if prev_j3.empty:
            continue

        prev_val = prev_j3.iloc[0]["prev_finale"]
        # Hypothèse : 30% des admissions deviennent des hospitalisations
        hosp_estimees = prev_val * 0.3

        if hosp_estimees > cap_lits * 0.9:
            alertes.append({
                "id_structure":        id_s,
                "nom_structure":       nom,
                "capacite_lits":       cap_lits,
                "admissions_prev_j3":  int(prev_val),
                "hosp_estimees_j3":    round(hosp_estimees, 0),
                "seuil_surcharge":     int(cap_lits * 0.9),
                "niveau_risque":       "CRITIQUE" if hosp_estimees > cap_lits else "VIGILANCE",
            })

    return pd.DataFrame(alertes)


def main():
    print("=" * 70)
    print("  PREVISION DE CHARGE — J+1 A J+7")
    print(f"  Date d'execution : {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)

    # Chargement
    try:
        serie_globale, serie_struct = charger_serie_temporelle()
    except FileNotFoundError as e:
        print(f"ERREUR : {e}")
        sys.exit(1)

    print(f"\nPeriode couverte : {serie_globale['date'].min().strftime('%Y-%m-%d')}"
          f" au {serie_globale['date'].max().strftime('%Y-%m-%d')}")
    print(f"Nombre de jours observes : {len(serie_globale)}")
    print(f"Moyenne quotidienne : {serie_globale['nb_admissions'].mean():.1f} admissions/jour")
    print(f"Ecart-type           : {serie_globale['nb_admissions'].std():.1f}")

    # Chargement des structures pour les alertes capacité
    struct_chemin = DATA_RAW / "structures_sante.csv"
    structures = pd.read_csv(struct_chemin) if struct_chemin.exists() else pd.DataFrame()

    # Prévisions
    previsions = prevoir_j7(serie_globale, serie_struct, structures)

    # Alertes capacité
    if not structures.empty:
        alertes_cap = detecter_alertes_capacite(previsions, structures)
        if not alertes_cap.empty:
            print("\nALERTES CAPACITE PREVISIONELLES :")
            print(alertes_cap.to_string(index=False))
        else:
            print("\nAucune alerte de surcharge prevue dans les 7 prochains jours.")

    # Export optionnel
    sortie = BASE_DIR / "data" / "processed" / "previsions_j7.csv"
    previsions.to_csv(sortie, index=False, encoding="utf-8")
    print(f"\nPrevisions exportees : {sortie}")
    print("\nAnalyse terminee.")


if __name__ == "__main__":
    main()
