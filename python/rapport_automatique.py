"""
rapport_automatique.py
======================
Génération automatique du rapport hebdomadaire de pilotage sanitaire.

Le rapport produit :
  - Un fichier Markdown horodaté (rapports/rapport_YYYYMMDD.md)
  - Un résumé des KPIs de la semaine écoulée
  - La liste des alertes actives (épidémies, stocks, occupation)
  - La comparaison avec la semaine précédente
  - Les prévisions de charge J+7

Usage :
    python python/rapport_automatique.py

    # Pour générer le rapport pour une semaine précise :
    python python/rapport_automatique.py --semaine 2025-10-14

Dépendances : pandas, numpy, pyyaml
"""

import argparse
import os
import sys
import yaml
import warnings
from pathlib import Path
from datetime import datetime, date, timedelta
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

BASE_DIR    = Path(__file__).resolve().parent.parent
DATA_RAW    = BASE_DIR / "data" / "raw"
CONFIG_DIR  = BASE_DIR / "config"
RAPPORTS_DIR = BASE_DIR / "rapports"


# ──────────────────────────────────────────────
# Utilitaires
# ──────────────────────────────────────────────

def charger_config() -> dict:
    chemin = CONFIG_DIR / "seuils_alertes.yaml"
    if chemin.exists():
        with open(chemin, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {
        "mortalite": {"critique": 10.0, "vigilance": 5.0},
        "occupation_lits": {"surcharge": 100.0, "optimal": 80.0},
        "stocks": {"couverture_min_jours": 30},
        "epidemie": {"facteur_alerte": 1.0, "facteur_vigilance": 0.75},
    }


def charger_toutes_donnees() -> dict:
    fichiers = {
        "consultations":    "consultations.csv",
        "patients":         "patients.csv",
        "maladies":         "maladies.csv",
        "structures":       "structures_sante.csv",
        "personnel":        "personnel_medical.csv",
        "medicaments":      "medicaments.csv",
        "stocks":           "stocks_medicaments.csv",
    }
    dfs = {}
    for nom, fichier in fichiers.items():
        chemin = DATA_RAW / fichier
        if chemin.exists():
            dfs[nom] = pd.read_csv(chemin, encoding="utf-8")
    return dfs


def semaine_courante(date_ref: date = None):
    """Retourne (date_debut, date_fin) de la semaine de référence."""
    if date_ref is None:
        date_ref = date.today()
    lundi = date_ref - timedelta(days=date_ref.weekday())
    dimanche = lundi + timedelta(days=6)
    return lundi, dimanche


# ──────────────────────────────────────────────
# Calculs KPIs
# ──────────────────────────────────────────────

def kpis_semaine(df_cons: pd.DataFrame, debut: date, fin: date) -> dict:
    """Calcule les KPIs pour une semaine donnée."""
    masque = (
        (df_cons["date_admission"] >= pd.Timestamp(debut)) &
        (df_cons["date_admission"] <= pd.Timestamp(fin))
    )
    semaine = df_cons[masque]

    termines = semaine[semaine["flag_termine"] == 1]

    kpis = {
        "debut":                debut.strftime("%d/%m/%Y"),
        "fin":                  fin.strftime("%d/%m/%Y"),
        "total_consultations":  len(semaine),
        "patients_distincts":   semaine["id_patient"].nunique(),
        "hospitalisations":     (semaine["type_consultation"] == "Hospitalisation").sum(),
        "urgences":             (semaine["mode_admission"] == "Urgence").sum(),
        "deces":                semaine["flag_deces"].sum(),
        "guerisons":            (semaine["issue"] == "Guérison").sum(),
        "transferts":           (semaine["issue"] == "Transfert").sum(),
        "en_cours":             (semaine["issue"] == "En cours").sum(),
        "taux_mortalite":       round(
            semaine["flag_deces"].sum() / max(len(termines), 1) * 100, 2
        ),
        "dms_moy":              round(semaine["duree_sejour_jours"].mean(), 1),
        "cout_total_fcfa":      int(semaine["cout_fcfa"].sum()),
        "cout_moyen_fcfa":      int(semaine["cout_fcfa"].mean()),
    }

    # Répartition par pathologie (top 5)
    top_patho = (
        semaine.groupby("code_maladie")
        .size().reset_index(name="cas")
        .sort_values("cas", ascending=False)
        .head(5)
    )
    kpis["top_pathologies"] = top_patho.to_dict("records")

    # Répartition par structure (top 5)
    top_struct = (
        semaine.groupby("id_structure")
        .size().reset_index(name="cas")
        .sort_values("cas", ascending=False)
        .head(5)
    )
    kpis["top_structures"] = top_struct.to_dict("records")

    return kpis


def alertes_epidemiques(df_cons: pd.DataFrame, maladies: pd.DataFrame,
                         debut: date, config: dict) -> list:
    """Retourne la liste des alertes épidémiques de la semaine."""
    masque = df_cons["date_admission"] >= pd.Timestamp(debut - timedelta(days=28))
    recents = df_cons[masque]

    groupe = recents.groupby("code_maladie").size().reset_index(name="cas_4sem")
    groupe["moy_hebdo"] = (groupe["cas_4sem"] / 4).round(1)

    if not maladies.empty:
        groupe = groupe.merge(
            maladies[["code_maladie", "nom_maladie", "seuil_alerte_hebdo"]],
            on="code_maladie", how="left"
        )

    facteur = config.get("epidemie", {}).get("facteur_alerte", 1.0)
    vigilance = config.get("epidemie", {}).get("facteur_vigilance", 0.75)

    alertes = []
    for _, row in groupe.iterrows():
        seuil = row.get("seuil_alerte_hebdo", 10)
        ratio = row["moy_hebdo"] / max(seuil, 1)
        if ratio >= facteur:
            alertes.append({
                "pathologie": row.get("nom_maladie", row["code_maladie"]),
                "moy_hebdo":  row["moy_hebdo"],
                "seuil":      seuil,
                "ratio":      round(ratio, 2),
                "niveau":     "ALERTE EPIDEMIQUE",
            })
        elif ratio >= vigilance:
            alertes.append({
                "pathologie": row.get("nom_maladie", row["code_maladie"]),
                "moy_hebdo":  row["moy_hebdo"],
                "seuil":      seuil,
                "ratio":      round(ratio, 2),
                "niveau":     "VIGILANCE",
            })

    return sorted(alertes, key=lambda x: x["ratio"], reverse=True)


def alertes_stocks(df_stocks: pd.DataFrame, medicaments: pd.DataFrame,
                   structures: pd.DataFrame, config: dict) -> list:
    """Retourne la liste des médicaments en alerte de stock."""
    # Dernier relevé par structure × médicament
    dernier = (
        df_stocks.sort_values("date_releve")
        .groupby(["id_structure", "code_medicament"])
        .last()
        .reset_index()
    )

    critiques = dernier[dernier["statut_stock"].isin(["Critique", "Faible"])].copy()

    if not medicaments.empty:
        critiques = critiques.merge(
            medicaments[["code_medicament", "nom_medicament", "classe_therapeutique"]],
            on="code_medicament", how="left"
        )

    if not structures.empty:
        critiques = critiques.merge(
            structures[["id_structure", "nom_structure", "ville"]],
            on="id_structure", how="left"
        )

    # Jours de couverture estimés
    critiques["jours_couverture"] = np.where(
        critiques["sorties_mois"] > 0,
        (critiques["stock_fin_mois"] / (critiques["sorties_mois"] / 30)).round(0),
        999
    )

    seuil_couverture = config.get("stocks", {}).get("couverture_min_jours", 30)
    critiques_filtre = critiques[
        critiques["jours_couverture"] < seuil_couverture * 2
    ].sort_values("jours_couverture")

    return critiques_filtre.head(15).to_dict("records")


def variation_semaine(kpis_s: dict, kpis_prec: dict) -> dict:
    """Calcule les variations entre deux semaines."""
    variations = {}
    for cle in ["total_consultations", "deces", "hospitalisations", "urgences"]:
        val_s    = kpis_s.get(cle, 0)
        val_prec = kpis_prec.get(cle, 0)
        if val_prec > 0:
            var_pct = round((val_s - val_prec) / val_prec * 100, 1)
        else:
            var_pct = 0.0
        variations[cle] = {
            "semaine": val_s,
            "precedente": val_prec,
            "variation_pct": var_pct,
            "symbole": "+" if var_pct >= 0 else "",
        }
    return variations


# ──────────────────────────────────────────────
# Génération du rapport Markdown
# ──────────────────────────────────────────────

def generer_rapport(kpis: dict, kpis_prec: dict, alertes_epi: list,
                    alertes_stk: list, maladies: pd.DataFrame,
                    structures: pd.DataFrame) -> str:
    """
    Génère le contenu Markdown du rapport hebdomadaire.

    Returns:
        Contenu Markdown complet du rapport
    """
    now = datetime.now().strftime("%d/%m/%Y à %H:%M")
    variations = variation_semaine(kpis, kpis_prec)

    # Calcul du statut global de la semaine
    nb_alertes = len([a for a in alertes_epi if a["niveau"] == "ALERTE EPIDEMIQUE"])
    nb_vigilance = len([a for a in alertes_epi if a["niveau"] == "VIGILANCE"])
    nb_stocks_crit = len([s for s in alertes_stk if s.get("statut_stock") == "Critique"])

    if nb_alertes > 0 or kpis["taux_mortalite"] > 10:
        statut_global = "SITUATION CRITIQUE — Action immédiate requise"
        icone_statut  = "ROUGE"
    elif nb_vigilance > 0 or kpis["taux_mortalite"] > 5:
        statut_global = "VIGILANCE — Suivi renforcé nécessaire"
        icone_statut  = "ORANGE"
    else:
        statut_global = "Situation stable — Surveillance routinière"
        icone_statut  = "VERT"

    lignes = []
    lignes.append(f"# Rapport Hebdomadaire de Pilotage Sanitaire")
    lignes.append(f"")
    lignes.append(f"**Période :** Semaine du {kpis['debut']} au {kpis['fin']}")
    lignes.append(f"**Généré le :** {now}")
    lignes.append(f"**Statut global :** [{icone_statut}] {statut_global}")
    lignes.append(f"")
    lignes.append("---")
    lignes.append("")

    # ── Section 1 : KPIs de la semaine ──
    lignes.append("## 1. Indicateurs Clés de la Semaine")
    lignes.append("")
    lignes.append("| Indicateur | Semaine courante | Semaine précédente | Variation |")
    lignes.append("|---|---|---|---|")

    for cle, label in [
        ("total_consultations", "Consultations totales"),
        ("hospitalisations",    "Hospitalisations"),
        ("urgences",            "Admissions en urgence"),
        ("deces",               "Décès"),
    ]:
        v = variations.get(cle, {})
        var_txt = f"{v.get('symbole','')}{v.get('variation_pct', 0):.1f}%"
        lignes.append(
            f"| {label} | **{v.get('semaine', 0)}** "
            f"| {v.get('precedente', 0)} | {var_txt} |"
        )

    lignes.append("")
    lignes.append("### Indicateurs de qualité des soins")
    lignes.append("")
    lignes.append(f"- **Taux de mortalité :** {kpis['taux_mortalite']:.2f}%")
    lignes.append(f"- **Durée Moyenne de Séjour (DMS) :** {kpis['dms_moy']:.1f} jours")
    lignes.append(f"- **Patients distincts pris en charge :** {kpis['patients_distincts']}")
    lignes.append(f"- **Guérisons confirmées :** {kpis['guerisons']}")
    lignes.append(f"- **Transferts :** {kpis['transferts']}")
    lignes.append(f"- **Patients encore hospitalisés :** {kpis['en_cours']}")
    lignes.append("")

    # ── Section 2 : Alertes épidémiques ──
    lignes.append("## 2. Situation Épidémique")
    lignes.append("")

    if alertes_epi:
        lignes.append(f"**{len(alertes_epi)} pathologie(s) en situation d'alerte ou de vigilance.**")
        lignes.append("")
        lignes.append("| Pathologie | Moy. hebdo (cas) | Seuil OMS | Ratio | Niveau |")
        lignes.append("|---|---|---|---|---|")
        for a in alertes_epi:
            lignes.append(
                f"| {a['pathologie']} | {a['moy_hebdo']} | {a['seuil']} "
                f"| {a['ratio']}x | **{a['niveau']}** |"
            )
    else:
        lignes.append("Aucune alerte épidémique active. Situation sous contrôle.")

    lignes.append("")

    # ── Top pathologies ──
    lignes.append("### Top 5 pathologies de la semaine")
    lignes.append("")
    lignes.append("| # | Code | Nombre de cas |")
    lignes.append("|---|---|---|")
    for i, p in enumerate(kpis.get("top_pathologies", []), start=1):
        nom_patho = p["code_maladie"]
        if not maladies.empty:
            m = maladies[maladies["code_maladie"] == p["code_maladie"]]
            if not m.empty:
                nom_patho = m.iloc[0]["nom_maladie"]
        lignes.append(f"| {i} | {nom_patho} | {p['cas']} |")

    lignes.append("")

    # ── Section 3 : Stocks ──
    lignes.append("## 3. Situation des Stocks de Médicaments")
    lignes.append("")

    if alertes_stk:
        critiques = [s for s in alertes_stk if s.get("statut_stock") == "Critique"]
        faibles   = [s for s in alertes_stk if s.get("statut_stock") == "Faible"]
        lignes.append(f"- Références en rupture critique : **{len(critiques)}**")
        lignes.append(f"- Références en stock faible : **{len(faibles)}**")
        lignes.append("")
        lignes.append("### Médicaments à commander en priorité")
        lignes.append("")
        lignes.append("| Médicament | Structure | Stock actuel | Jours couverture | Statut |")
        lignes.append("|---|---|---|---|---|")
        for s in alertes_stk[:10]:
            nom_med   = s.get("nom_medicament", s.get("code_medicament", "?"))
            nom_struc = s.get("nom_structure",  s.get("id_structure", "?"))
            jours     = s.get("jours_couverture", "?")
            statut    = s.get("statut_stock", "?")
            lignes.append(
                f"| {nom_med} | {nom_struc} | {s.get('stock_fin_mois', '?')} "
                f"| {jours} j | **{statut}** |"
            )
    else:
        lignes.append("Stocks satisfaisants pour tous les médicaments essentiels.")

    lignes.append("")

    # ── Section 4 : Structures actives ──
    lignes.append("## 4. Activité par Structure")
    lignes.append("")
    lignes.append("| # | Structure | Consultations |")
    lignes.append("|---|---|---|")
    for i, s in enumerate(kpis.get("top_structures", []), start=1):
        nom_struc = s["id_structure"]
        if not structures.empty:
            st = structures[structures["id_structure"] == s["id_structure"]]
            if not st.empty:
                nom_struc = st.iloc[0]["nom_structure"]
        lignes.append(f"| {i} | {nom_struc} | {s['cas']} |")

    lignes.append("")

    # ── Section 5 : Recommandations ──
    lignes.append("## 5. Recommandations")
    lignes.append("")

    recommandations = []
    if kpis["taux_mortalite"] > 10:
        recommandations.append(
            "**[URGENT]** Taux de mortalité critique (> 10%). "
            "Audit clinique immédiat des protocoles de prise en charge."
        )
    elif kpis["taux_mortalite"] > 5:
        recommandations.append(
            "**[VIGILANCE]** Taux de mortalité élevé (> 5%). "
            "Révision des protocoles thérapeutiques recommandée."
        )

    for a in alertes_epi:
        if a["niveau"] == "ALERTE EPIDEMIQUE":
            recommandations.append(
                f"**[EPIDEMIE]** Alerte pour {a['pathologie']} — "
                f"Notifier immédiatement la Direction de la Santé. "
                f"Renforcer les mesures de prévention."
            )

    if nb_stocks_crit > 0:
        recommandations.append(
            f"**[STOCKS]** {nb_stocks_crit} médicament(s) en rupture critique. "
            "Passer les commandes d'approvisionnement en urgence auprès de l'ONAPHARM."
        )

    if not recommandations:
        recommandations.append(
            "Maintenir la surveillance épidémiologique de routine. "
            "Aucune action d'urgence requise cette semaine."
        )

    for rec in recommandations:
        lignes.append(f"- {rec}")

    lignes.append("")
    lignes.append("---")
    lignes.append("")
    lignes.append("*Rapport généré automatiquement par le système de pilotage sanitaire.*")
    lignes.append(f"*Auteur du système : Samuel Jude Sendzi — Chef de Projet Digital & Consultant SI*")
    lignes.append("")

    return "\n".join(lignes)


# ──────────────────────────────────────────────
# Point d'entrée
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Rapport hebdomadaire sanitaire")
    parser.add_argument(
        "--semaine", type=str, default=None,
        help="Date de référence YYYY-MM-DD (lundi de la semaine cible). Par défaut : semaine courante."
    )
    args = parser.parse_args()

    print("=" * 70)
    print("  GENERATION DU RAPPORT HEBDOMADAIRE DE PILOTAGE SANITAIRE")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)

    # Date de référence
    if args.semaine:
        date_ref = datetime.strptime(args.semaine, "%Y-%m-%d").date()
    else:
        # Utilise la date maximale des données (car données fictives 2024-2025)
        date_ref = None

    # Chargement
    config = charger_config()
    dfs    = charger_toutes_donnees()

    if "consultations" not in dfs:
        print("ERREUR : consultations.csv introuvable.")
        sys.exit(1)

    df = dfs["consultations"].copy()
    df["date_admission"] = pd.to_datetime(df["date_admission"], errors="coerce")
    df["date_sortie"]    = pd.to_datetime(df["date_sortie"],    errors="coerce")
    df["flag_termine"]   = (~df["date_sortie"].isna()).astype(int)
    df["flag_deces"]     = (df["issue"] == "Décès").astype(int)
    df["duree_sejour_jours"] = pd.to_numeric(df["duree_sejour_jours"], errors="coerce")
    df["cout_fcfa"]      = pd.to_numeric(df["cout_fcfa"], errors="coerce").fillna(0)

    # Si pas de date de référence, utiliser la dernière semaine des données
    if date_ref is None:
        date_max = df["date_admission"].max().date()
        # Semaine complète la plus récente
        date_ref = date_max - timedelta(days=date_max.weekday())

    debut_s, fin_s    = semaine_courante(date_ref)
    debut_pr, fin_pr  = semaine_courante(date_ref - timedelta(weeks=1))

    print(f"\nSemaine analysee : {debut_s.strftime('%d/%m/%Y')} au {fin_s.strftime('%d/%m/%Y')}")
    print(f"Semaine precedente : {debut_pr.strftime('%d/%m/%Y')} au {fin_pr.strftime('%d/%m/%Y')}")

    # KPIs
    kpis      = kpis_semaine(df, debut_s, fin_s)
    kpis_prec = kpis_semaine(df, debut_pr, fin_pr)

    print(f"\nKPIs semaine :")
    print(f"  Consultations : {kpis['total_consultations']}")
    print(f"  Deces         : {kpis['deces']}")
    print(f"  Taux mortalite: {kpis['taux_mortalite']}%")

    # Alertes
    maladies   = dfs.get("maladies", pd.DataFrame())
    structures = dfs.get("structures", pd.DataFrame())
    stocks     = dfs.get("stocks", pd.DataFrame())
    medicaments = dfs.get("medicaments", pd.DataFrame())

    alertes_epi = alertes_epidemiques(df, maladies, debut_s, config)
    alertes_stk = alertes_stocks(stocks, medicaments, structures, config) if not stocks.empty else []

    print(f"  Alertes epidemiques : {len(alertes_epi)}")
    print(f"  Alertes stocks      : {len(alertes_stk)}")

    # Génération du rapport
    contenu = generer_rapport(
        kpis, kpis_prec, alertes_epi, alertes_stk, maladies, structures
    )

    # Sauvegarde
    RAPPORTS_DIR.mkdir(exist_ok=True)
    nom_fichier = f"rapport_{debut_s.strftime('%Y%m%d')}.md"
    chemin_sortie = RAPPORTS_DIR / nom_fichier

    with open(chemin_sortie, "w", encoding="utf-8") as f:
        f.write(contenu)

    print(f"\nRapport genere : {chemin_sortie}")
    print(f"Taille         : {len(contenu)} caracteres")
    print("\nGeneration terminee.")


if __name__ == "__main__":
    main()
