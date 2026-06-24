"""
analyse_epidemio.py
===================
Analyse des tendances épidémiologiques pour le dashboard de pilotage sanitaire.

Fonctionnalités :
  - Chargement et nettoyage des données CSV
  - Calcul des indicateurs OMS : incidence, létalité, taux d'attaque
  - Détection automatique des seuils d'alerte par pathologie
  - Génération d'un rapport d'alertes actives
  - Analyse de la saisonnalité (mois de pointe)

Usage :
    python python/analyse_epidemio.py

Dépendances : pandas, numpy, pyyaml (voir requirements.txt)
"""

import os
import sys
import yaml
import warnings
import pandas as pd
import numpy as np
from datetime import date, datetime, timedelta
from pathlib import Path

warnings.filterwarnings("ignore")

# ──────────────────────────────────────────────
# Configuration des chemins
# ──────────────────────────────────────────────

BASE_DIR  = Path(__file__).resolve().parent.parent
DATA_RAW  = BASE_DIR / "data" / "raw"
CONFIG_DIR = BASE_DIR / "config"

def charger_config() -> dict:
    """Charge le fichier de configuration des seuils d'alerte."""
    chemin = CONFIG_DIR / "seuils_alertes.yaml"
    if chemin.exists():
        with open(chemin, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    # Valeurs par défaut si le fichier est absent
    return {
        "mortalite": {"critique": 10.0, "vigilance": 5.0},
        "occupation_lits": {"surcharge": 100.0, "optimal": 80.0},
        "stocks": {"couverture_min_jours": 30},
        "epidemie": {"facteur_alerte": 1.0, "facteur_vigilance": 0.75},
    }


def charger_donnees() -> dict:
    """
    Charge tous les fichiers CSV bruts dans des DataFrames pandas.
    Retourne un dictionnaire nommé.
    """
    print("Chargement des donnees...")
    dfs = {}
    fichiers = {
        "consultations":    "consultations.csv",
        "patients":         "patients.csv",
        "maladies":         "maladies.csv",
        "structures":       "structures_sante.csv",
        "personnel":        "personnel_medical.csv",
        "medicaments":      "medicaments.csv",
        "stocks":           "stocks_medicaments.csv",
    }
    for nom, fichier in fichiers.items():
        chemin = DATA_RAW / fichier
        if chemin.exists():
            dfs[nom] = pd.read_csv(chemin, encoding="utf-8")
            print(f"  {nom:20s}: {len(dfs[nom]):>6} lignes")
        else:
            print(f"  AVERTISSEMENT: {fichier} introuvable")
    return dfs


def preparer_consultations(dfs: dict) -> pd.DataFrame:
    """
    Prépare la table de consultations avec les colonnes calculées nécessaires.
    """
    df = dfs["consultations"].copy()

    # Conversion des dates
    df["date_admission"] = pd.to_datetime(df["date_admission"], errors="coerce")
    df["date_sortie"]    = pd.to_datetime(df["date_sortie"],    errors="coerce")

    # Colonnes temporelles
    df["annee"]      = df["date_admission"].dt.year
    df["mois"]       = df["date_admission"].dt.month
    df["semaine"]    = df["date_admission"].dt.isocalendar().week.astype(int)
    df["annee_mois"] = df["date_admission"].dt.to_period("M")

    # Jointure patients pour l'âge
    if "patients" in dfs:
        pat = dfs["patients"][["id_patient", "date_naissance"]].copy()
        pat["date_naissance"] = pd.to_datetime(pat["date_naissance"], errors="coerce")
        df = df.merge(pat, on="id_patient", how="left")
        df["age"] = (df["date_admission"] - df["date_naissance"]).dt.days // 365
        df["tranche_age"] = pd.cut(
            df["age"],
            bins=[-1, 4, 14, 29, 59, 150],
            labels=["< 5 ans", "5-14 ans", "15-29 ans", "30-59 ans", "60 ans +"]
        )

    # Flags booléens
    df["flag_deces"]    = (df["issue"] == "Décès").astype(int)
    df["flag_urgence"]  = (df["mode_admission"] == "Urgence").astype(int)
    df["flag_en_cours"] = (df["issue"] == "En cours").astype(int)
    df["flag_termine"]  = (~df["date_sortie"].isna()).astype(int)

    return df


# ──────────────────────────────────────────────
# Calculs d'indicateurs OMS
# ──────────────────────────────────────────────

def calculer_taux_mortalite(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcule le taux de mortalité par pathologie.
    Formule OMS : Décès / Cas confirmés × 100

    Args:
        df: DataFrame des consultations préparé

    Returns:
        DataFrame agrégé avec taux de mortalité par pathologie
    """
    termine = df[df["flag_termine"] == 1]
    groupe = termine.groupby("code_maladie").agg(
        total_cas    = ("id_consultation", "count"),
        total_deces  = ("flag_deces", "sum"),
    ).reset_index()

    groupe["taux_mortalite_pct"] = np.where(
        groupe["total_cas"] > 0,
        (groupe["total_deces"] / groupe["total_cas"] * 100).round(2),
        0.0
    )
    return groupe.sort_values("taux_mortalite_pct", ascending=False)


def calculer_incidence(df: pd.DataFrame, maladies: pd.DataFrame,
                       populations: dict = None) -> pd.DataFrame:
    """
    Calcule le taux d'incidence mensuel pour 10 000 habitants.
    Populations fictives par région si non fournies.

    Args:
        df: Consultations préparées
        maladies: Table de référence des pathologies
        populations: Dictionnaire {region: population}

    Returns:
        DataFrame avec taux d'incidence par mois/pathologie/région
    """
    if populations is None:
        populations = {
            "Brazzaville": 2000000,
            "Kouilou":     1100000,
            "Niari":        250000,
            "Cuvette":      180000,
            "Likouala":     130000,
            "Sangha":        95000,
            "Lékoumou":      80000,
            "Pool":         140000,
            "Bouenza":      200000,
        }

    # Jointure avec les structures pour obtenir la région
    if "id_structure" in df.columns:
        # Les structures sont chargées séparément, utilisation directe du df enrichi
        pass

    groupe = df.groupby(["code_maladie", "annee", "mois"]).agg(
        nb_cas = ("id_consultation", "count")
    ).reset_index()

    # Ajout nom de la maladie
    if not maladies.empty:
        groupe = groupe.merge(
            maladies[["code_maladie", "nom_maladie", "seuil_alerte_hebdo"]],
            on="code_maladie", how="left"
        )

    # Population nationale totale (somme)
    pop_totale = sum(populations.values())
    groupe["taux_incidence_pour_10000"] = (
        groupe["nb_cas"] / pop_totale * 10000
    ).round(3)

    return groupe.sort_values(["annee", "mois", "nb_cas"], ascending=[True, True, False])


def detecter_alertes_epidemiques(df: pd.DataFrame, maladies: pd.DataFrame,
                                  config: dict) -> pd.DataFrame:
    """
    Détecte les pathologies en situation d'alerte épidémique.

    Méthode :
      - Calcul du nombre moyen de cas par semaine sur les 4 dernières semaines
      - Comparaison au seuil d'alerte OMS de chaque pathologie

    Args:
        df: Consultations préparées
        maladies: Table des pathologies avec seuils
        config: Configuration des seuils

    Returns:
        DataFrame des alertes triées par criticité
    """
    # Fenêtre : 28 derniers jours dans les données
    date_max  = df["date_admission"].max()
    date_ref  = date_max - timedelta(days=28)
    recents   = df[df["date_admission"] >= date_ref]

    groupe = recents.groupby("code_maladie").agg(
        cas_4_semaines = ("id_consultation", "count")
    ).reset_index()

    groupe["moy_hebdo_estimee"] = (groupe["cas_4_semaines"] / 4).round(1)

    # Jointure avec les seuils
    groupe = groupe.merge(
        maladies[["code_maladie", "nom_maladie", "seuil_alerte_hebdo",
                  "declaration_obligatoire"]],
        on="code_maladie", how="left"
    )

    facteur_alerte    = config.get("epidemie", {}).get("facteur_alerte", 1.0)
    facteur_vigilance = config.get("epidemie", {}).get("facteur_vigilance", 0.75)

    def classer_alerte(row):
        ratio = row["moy_hebdo_estimee"] / max(row["seuil_alerte_hebdo"], 1)
        if ratio >= facteur_alerte:
            return "ALERTE"
        elif ratio >= facteur_vigilance:
            return "VIGILANCE"
        return "Normal"

    groupe["niveau_alerte"] = groupe.apply(classer_alerte, axis=1)
    groupe["ratio_seuil"]   = (
        groupe["moy_hebdo_estimee"] / groupe["seuil_alerte_hebdo"].clip(lower=1)
    ).round(2)

    alertes = groupe[groupe["niveau_alerte"].isin(["ALERTE", "VIGILANCE"])].copy()
    alertes = alertes.sort_values("ratio_seuil", ascending=False)
    return alertes


def analyser_saisonnalite(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identifie les mois de pointe pour chaque pathologie (saisonnalité).

    Returns:
        DataFrame avec mois moyen de cas par pathologie sur la période
    """
    mois_libelles = {
        1: "Janvier", 2: "Fevrier", 3: "Mars", 4: "Avril",
        5: "Mai", 6: "Juin", 7: "Juillet", 8: "Aout",
        9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Decembre"
    }

    groupe = df.groupby(["code_maladie", "mois"]).agg(
        cas_total = ("id_consultation", "count")
    ).reset_index()

    # Nombre d'années dans les données
    nb_annees = max(df["annee"].nunique(), 1)
    groupe["moy_annuelle"] = (groupe["cas_total"] / nb_annees).round(1)
    groupe["mois_libelle"] = groupe["mois"].map(mois_libelles)

    return groupe.sort_values(["code_maladie", "cas_total"], ascending=[True, False])


def calculer_indicateurs_structures(df: pd.DataFrame,
                                     structures: pd.DataFrame) -> pd.DataFrame:
    """
    Calcule les indicateurs de performance par structure.

    Returns:
        DataFrame avec KPIs par structure pour l'année la plus récente
    """
    annee_max = df["annee"].max()
    df_an = df[df["annee"] == annee_max]

    groupe = df_an.groupby("id_structure").agg(
        total_consultations = ("id_consultation", "count"),
        total_deces         = ("flag_deces", "sum"),
        hospitalisations    = ("type_consultation",
                                lambda x: (x == "Hospitalisation").sum()),
        urgences            = ("flag_urgence", "sum"),
        dms_moy             = ("duree_sejour_jours", "mean"),
    ).reset_index()

    groupe["taux_mortalite_pct"] = np.where(
        groupe["total_consultations"] > 0,
        (groupe["total_deces"] / groupe["total_consultations"] * 100).round(2),
        0.0
    )

    # Jointure avec les informations de structure
    if not structures.empty:
        groupe = groupe.merge(
            structures[["id_structure", "nom_structure", "ville",
                         "type_structure", "capacite_lits"]],
            on="id_structure", how="left"
        )

    return groupe.sort_values("total_consultations", ascending=False)


# ──────────────────────────────────────────────
# Affichage des résultats
# ──────────────────────────────────────────────

def afficher_section(titre: str, largeur: int = 70):
    print("\n" + "=" * largeur)
    print(f"  {titre}")
    print("=" * largeur)


def afficher_alertes(alertes: pd.DataFrame):
    afficher_section("ALERTES EPIDEMIQUES ACTIVES")
    if alertes.empty:
        print("  Aucune alerte active — situation normale.")
        return

    for _, row in alertes.iterrows():
        niveau = row["niveau_alerte"]
        prefixe = "[ALERTE]   " if niveau == "ALERTE" else "[VIGILANCE]"
        print(
            f"  {prefixe} {row.get('nom_maladie', row['code_maladie']):<30} "
            f"| Moy/sem: {row['moy_hebdo_estimee']:>5.1f} cas "
            f"| Seuil: {row['seuil_alerte_hebdo']:>4} "
            f"| Ratio: {row['ratio_seuil']:>4.2f}x"
        )


def afficher_mortalite(mortalite: pd.DataFrame, maladies: pd.DataFrame):
    afficher_section("TAUX DE MORTALITE PAR PATHOLOGIE (top 10)")
    df = mortalite.merge(
        maladies[["code_maladie", "nom_maladie", "taux_letalite_ref_pct"]],
        on="code_maladie", how="left"
    ).head(10)

    en_tete = f"  {'Pathologie':<35} {'Cas':>6} {'Deces':>6} {'Obs%':>7} {'OMS%':>7} {'Ecart':>7}"
    print(en_tete)
    print("  " + "-" * 65)
    for _, row in df.iterrows():
        ecart = row["taux_mortalite_pct"] - row.get("taux_letalite_ref_pct", 0)
        flag  = " !" if ecart > 2 else ""
        print(
            f"  {row.get('nom_maladie', row['code_maladie']):<35} "
            f"{row['total_cas']:>6} "
            f"{row['total_deces']:>6} "
            f"{row['taux_mortalite_pct']:>6.2f}% "
            f"{row.get('taux_letalite_ref_pct', 0):>6.2f}% "
            f"{ecart:>+6.2f}%{flag}"
        )


def afficher_incidence(incidence: pd.DataFrame):
    afficher_section("INCIDENCE MENSUELLE (derniers 6 mois)")
    # Derniers 6 mois disponibles
    recents = incidence.tail(30)
    print(f"  {'Mois':>8} {'Pathologie':<30} {'Cas':>6} {'Inc/10k':>8}")
    print("  " + "-" * 55)
    for _, row in recents.iterrows():
        print(
            f"  {row['annee']}-{row['mois']:02d}  "
            f"{row.get('nom_maladie', row['code_maladie']):<30} "
            f"{row['nb_cas']:>6} "
            f"{row['taux_incidence_pour_10000']:>8.3f}"
        )


# ──────────────────────────────────────────────
# Point d'entrée principal
# ──────────────────────────────────────────────

def main():
    print("=" * 70)
    print("  ANALYSE EPIDEMIOLOGIQUE — SANTE PUBLIQUE CONGO")
    print(f"  Date d'execution : {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)

    # Chargement
    config = charger_config()
    dfs    = charger_donnees()

    if "consultations" not in dfs:
        print("ERREUR : fichier consultations.csv introuvable.")
        sys.exit(1)

    # Préparation
    df_cons = preparer_consultations(dfs)
    maladies = dfs.get("maladies", pd.DataFrame())
    structures = dfs.get("structures", pd.DataFrame())

    # Analyses
    mortalite = calculer_taux_mortalite(df_cons)
    incidence = calculer_incidence(df_cons, maladies)
    alertes   = detecter_alertes_epidemiques(df_cons, maladies, config)
    saison    = analyser_saisonnalite(df_cons)
    perf      = calculer_indicateurs_structures(df_cons, structures)

    # Affichage
    afficher_alertes(alertes)
    afficher_mortalite(mortalite, maladies)
    afficher_incidence(incidence)

    afficher_section("PERFORMANCE DES STRUCTURES (annee la plus recente)")
    cols_affich = ["nom_structure", "ville", "total_consultations",
                   "taux_mortalite_pct", "dms_moy"]
    cols_dispo  = [c for c in cols_affich if c in perf.columns]
    print(perf[cols_dispo].head(10).to_string(index=False))

    afficher_section("RESUME STATISTIQUE GLOBAL")
    annee_max = df_cons["annee"].max()
    df_an = df_cons[df_cons["annee"] == annee_max]
    print(f"  Annee analysee          : {annee_max}")
    print(f"  Total consultations     : {len(df_an):>6}")
    print(f"  Patients distincts      : {df_an['id_patient'].nunique():>6}")
    print(f"  Total deces             : {df_an['flag_deces'].sum():>6}")
    taux_mort = df_an[df_an["flag_termine"] == 1]["flag_deces"].sum() / \
                max(df_an["flag_termine"].sum(), 1) * 100
    print(f"  Taux mortalite global   : {taux_mort:>5.2f}%")
    dms_moy = df_an["duree_sejour_jours"].mean()
    print(f"  DMS moyenne             : {dms_moy:>5.1f} jours")
    print(f"  Alertes epidemiques     : {len(alertes):>6}")
    print()
    print("  Analyse terminee.")


if __name__ == "__main__":
    main()
