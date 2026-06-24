"""
generate_data.py
================
Génère tous les fichiers CSV fictifs pour le dashboard de pilotage sanitaire.
Données réalistes pour le Congo-Brazzaville (2024-2025).

Usage :
    python scripts/generate_data.py

Les fichiers sont écrits dans data/raw/
"""

import csv
import random
import os
from datetime import date, timedelta

# Graine pour la reproductibilité
random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ──────────────────────────────────────────────
# Données de référence
# ──────────────────────────────────────────────

VILLES = ["Brazzaville", "Pointe-Noire", "Dolisie", "Owando", "Impfondo",
          "Ouesso", "Sibiti", "Kinkala", "Madingou", "Mossendjo"]

PRENOMS_M = ["Jean-Paul", "Christian", "Rodrigue", "Médard", "Sylvestre",
             "Achille", "Gervais", "Hyacinthe", "Landry", "Parfait",
             "Serge", "Théodore", "Vianney", "Xavier", "Yves",
             "Cédric", "Désiré", "Firmin", "Gaston", "Henri"]

PRENOMS_F = ["Marie", "Sandrine", "Clarisse", "Bénédicte", "Joëlle",
             "Fortunée", "Grâce", "Hortense", "Isabelle", "Justine",
             "Laurence", "Mireille", "Nadège", "Odette", "Pascaline",
             "Rachel", "Solange", "Thérèse", "Ursule", "Véronique"]

NOMS = ["Moukala", "Ngoma", "Bitsindou", "Mavoungou", "Okamba",
        "Nzaba", "Poaty", "Taty", "Mouanda", "Loemba",
        "Ngoubili", "Massamba", "Kibangou", "Ntsiete", "Bouanga",
        "Moussoki", "Makaya", "Loubassou", "Ndinga", "Mpassi",
        "Koubemba", "Dzabana", "Bikouta", "Nkaya", "Wabela"]

PATHOLOGIES = [
    ("MAL", "Paludisme"),
    ("DIA", "Diarrhée aiguë"),
    ("IRA", "Infection respiratoire aiguë"),
    ("HTA", "Hypertension artérielle"),
    ("DIA2", "Diabète de type 2"),
    ("VIH", "VIH/SIDA"),
    ("TUB", "Tuberculose"),
    ("MAL_ENF", "Malnutrition aiguë sévère"),
    ("TRA", "Traumatisme/Accident"),
    ("PAL_GRV", "Paludisme grave"),
    ("MEN", "Méningite"),
    ("TYP", "Typhoïde"),
    ("RAG", "Rage"),
    ("CHO", "Choléra"),
    ("ROU", "Rougeole"),
]

TYPES_STRUCTURE = ["Hôpital général", "Centre de santé intégré", "Dispensaire",
                   "Hôpital de référence", "Maternité"]

SPECIALITES = ["Médecine générale", "Pédiatrie", "Gynécologie-Obstétrique",
               "Chirurgie", "Radiologie", "Pharmacie", "Laboratoire",
               "Ophtalmologie", "Dermatologie", "Cardiologie"]

ROLES = ["Médecin généraliste", "Pédiatre", "Sage-femme", "Infirmier(ère)",
         "Pharmacien(ne)", "Technicien de laboratoire", "Aide-soignant(e)",
         "Chirurgien(ne)", "Gynécologue", "Cardiologue"]

CLASSES_MEDICAMENT = ["Antipaludéen", "Antibiotique", "Antihypertenseur",
                      "Antidiabétique", "Antirétroviral", "Antituberculeux",
                      "Analgésique", "Antiémétique", "Antiparasitaire",
                      "Vaccin", "Soluté de réhydratation", "Vitamines"]

MEDICAMENTS_REF = [
    ("ACT001", "Artémether-Luméfantrine 20/120mg", "Antipaludéen", "Comprimé"),
    ("ACT002", "Artésunate injectable 60mg", "Antipaludéen", "Injectable"),
    ("AMO001", "Amoxicilline 500mg", "Antibiotique", "Comprimé"),
    ("CIP001", "Ciprofloxacine 500mg", "Antibiotique", "Comprimé"),
    ("MET001", "Métronidazole 500mg", "Antibiotique", "Comprimé"),
    ("AML001", "Amlodipine 5mg", "Antihypertenseur", "Comprimé"),
    ("ENP001", "Énalapril 10mg", "Antihypertenseur", "Comprimé"),
    ("HCT001", "Hydrochlorothiazide 25mg", "Antihypertenseur", "Comprimé"),
    ("MET002", "Metformine 500mg", "Antidiabétique", "Comprimé"),
    ("INS001", "Insuline NPH 100UI/mL", "Antidiabétique", "Injectable"),
    ("TDF001", "Ténofovir/Emtricitabine/Efavirenz", "Antirétroviral", "Comprimé"),
    ("ABC001", "Abacavir/Lamivudine", "Antirétroviral", "Comprimé"),
    ("RIF001", "Rifampicine 150mg", "Antituberculeux", "Comprimé"),
    ("INH001", "Isoniazide 100mg", "Antituberculeux", "Comprimé"),
    ("PZA001", "Pyrazinamide 500mg", "Antituberculeux", "Comprimé"),
    ("PAR001", "Paracétamol 500mg", "Analgésique", "Comprimé"),
    ("IBU001", "Ibuprofène 400mg", "Analgésique", "Comprimé"),
    ("DIB001", "Diclofénac 75mg", "Analgésique", "Injectable"),
    ("MET003", "Métoclopramide 10mg", "Antiémétique", "Comprimé"),
    ("OND001", "Ondansétron 4mg", "Antiémétique", "Comprimé"),
    ("MEB001", "Mébendazole 100mg", "Antiparasitaire", "Comprimé"),
    ("ALB001", "Albendazole 400mg", "Antiparasitaire", "Comprimé"),
    ("VAC001", "Vaccin anti-paludéen RTS,S", "Vaccin", "Injectable"),
    ("VAC002", "Vaccin DTP-HepB-Hib", "Vaccin", "Injectable"),
    ("VAC003", "Vaccin contre la rougeole", "Vaccin", "Injectable"),
    ("SRO001", "Sels de Réhydratation Orale", "Soluté de réhydratation", "Sachet"),
    ("SRL001", "Soluté de Ringer Lactate 500mL", "Soluté de réhydratation", "Perfusion"),
    ("VIT001", "Vitamine A 200 000 UI", "Vitamines", "Capsule"),
    ("VIT002", "Acide folique 5mg", "Vitamines", "Comprimé"),
    ("ZIN001", "Zinc 20mg", "Vitamines", "Comprimé"),
    ("FER001", "Sulfate ferreux 200mg", "Vitamines", "Comprimé"),
    ("COT001", "Cotrimoxazole 480mg", "Antibiotique", "Comprimé"),
    ("DOX001", "Doxycycline 100mg", "Antibiotique", "Comprimé"),
    ("CLO001", "Cloxacilline 500mg", "Antibiotique", "Comprimé"),
    ("GEN001", "Gentamicine 80mg/2mL", "Antibiotique", "Injectable"),
    ("CAR001", "Carbamazépine 200mg", "Analgésique", "Comprimé"),
    ("DIB002", "Diazépam 10mg/2mL", "Analgésique", "Injectable"),
    ("OXY001", "Ocytocine 10UI/mL", "Antiémétique", "Injectable"),
    ("ERG001", "Ergométrine 0,2mg", "Antiémétique", "Injectable"),
    ("KET001", "Kétamine 500mg/10mL", "Analgésique", "Injectable"),
    ("PRO001", "Propofol 200mg/20mL", "Analgésique", "Injectable"),
    ("HEP001", "Héparine sodique 5000UI/mL", "Antibiotique", "Injectable"),
    ("OML001", "Oméprazole 20mg", "Analgésique", "Comprimé"),
    ("CEF001", "Céfazoline 1g", "Antibiotique", "Injectable"),
    ("CRO001", "Ceftriaxone 1g", "Antibiotique", "Injectable"),
    ("AMP001", "Ampicilline 500mg", "Antibiotique", "Comprimé"),
    ("NYS001", "Nystatine 100 000 UI", "Antiparasitaire", "Comprimé"),
    ("FLU001", "Fluconazole 150mg", "Antiparasitaire", "Comprimé"),
    ("PRI001", "Primaquine 7,5mg", "Antipaludéen", "Comprimé"),
    ("CLO002", "Chloroquine 250mg", "Antipaludéen", "Comprimé"),
]


def date_aleatoire(debut: date, fin: date) -> date:
    delta = (fin - debut).days
    return debut + timedelta(days=random.randint(0, delta))


def str_date(d: date) -> str:
    return d.strftime("%Y-%m-%d")


# ──────────────────────────────────────────────
# 1. Structures de santé (15)
# ──────────────────────────────────────────────

def generer_structures():
    structures = []
    noms_structures = [
        ("HS001", "Hôpital Général de Brazzaville", "Hôpital général", "Brazzaville", 300, True),
        ("HS002", "Hôpital de Base de Pointe-Noire", "Hôpital de référence", "Pointe-Noire", 200, True),
        ("HS003", "Centre de Santé Intégré Moungali", "Centre de santé intégré", "Brazzaville", 80, False),
        ("HS004", "Centre de Santé Intégré Bacongo", "Centre de santé intégré", "Brazzaville", 60, False),
        ("HS005", "Hôpital Général de Dolisie", "Hôpital général", "Dolisie", 150, True),
        ("HS006", "Centre de Santé Intégré Owando", "Centre de santé intégré", "Owando", 50, False),
        ("HS007", "Dispensaire Rural d'Impfondo", "Dispensaire", "Impfondo", 30, False),
        ("HS008", "Maternité de Référence de Brazzaville", "Maternité", "Brazzaville", 100, True),
        ("HS009", "Centre de Santé Intégré Ouesso", "Centre de santé intégré", "Ouesso", 45, False),
        ("HS010", "Dispensaire de Sibiti", "Dispensaire", "Sibiti", 25, False),
        ("HS011", "Hôpital de District de Kinkala", "Hôpital général", "Kinkala", 80, True),
        ("HS012", "Centre de Santé Intégré Madingou", "Centre de santé intégré", "Madingou", 40, False),
        ("HS013", "Dispensaire de Mossendjo", "Dispensaire", "Mossendjo", 20, False),
        ("HS014", "Centre de Santé Intégré Talangaï", "Centre de santé intégré", "Brazzaville", 70, False),
        ("HS015", "Hôpital Général de Pointe-Noire Nord", "Hôpital général", "Pointe-Noire", 180, True),
    ]
    for s in noms_structures:
        id_s, nom, type_s, ville, lits, urgences = s
        structures.append({
            "id_structure": id_s,
            "nom_structure": nom,
            "type_structure": type_s,
            "ville": ville,
            "region": "Brazzaville" if ville == "Brazzaville" else
                      "Kouilou" if ville == "Pointe-Noire" else
                      "Niari" if ville in ["Dolisie", "Mossendjo"] else
                      "Cuvette" if ville == "Owando" else
                      "Likouala" if ville == "Impfondo" else
                      "Sangha" if ville == "Ouesso" else
                      "Lékoumou" if ville == "Sibiti" else
                      "Pool" if ville == "Kinkala" else
                      "Bouenza" if ville == "Madingou" else "Niari",
            "capacite_lits": lits,
            "service_urgences": "Oui" if urgences else "Non",
            "latitude": round(random.uniform(-5.5, 1.5), 4),
            "longitude": round(random.uniform(11.5, 18.5), 4),
            "date_creation": str_date(date_aleatoire(date(1960, 1, 1), date(2000, 12, 31))),
        })
    return structures


# ──────────────────────────────────────────────
# 2. Pathologies (maladies)
# ──────────────────────────────────────────────

def generer_maladies():
    maladies = []
    details = {
        "MAL":    ("Paludisme",                    "Infectieuse",       "Plasmodium falciparum", True),
        "DIA":    ("Diarrhée aiguë",               "Infectieuse",       "Bactérienne/Virale",    False),
        "IRA":    ("Infection respiratoire aiguë", "Infectieuse",       "Virale/Bactérienne",    False),
        "HTA":    ("Hypertension artérielle",      "Chronique",         "Idiopathique",          False),
        "DIA2":   ("Diabète de type 2",            "Chronique",         "Métabolique",           False),
        "VIH":    ("VIH/SIDA",                     "Infectieuse",       "VIH-1",                 True),
        "TUB":    ("Tuberculose",                  "Infectieuse",       "Mycobacterium tuberculosis", True),
        "MAL_ENF":("Malnutrition aiguë sévère",    "Nutritionnelle",    "Carence protéino-calorique", False),
        "TRA":    ("Traumatisme/Accident",         "Traumatique",       "Cause externe",         False),
        "PAL_GRV":("Paludisme grave",              "Infectieuse",       "Plasmodium falciparum", True),
        "MEN":    ("Méningite",                    "Infectieuse",       "Bactérienne/Virale",    True),
        "TYP":    ("Typhoïde",                     "Infectieuse",       "Salmonella typhi",      True),
        "RAG":    ("Rage",                         "Infectieuse",       "Lyssavirus",            True),
        "CHO":    ("Choléra",                      "Infectieuse",       "Vibrio cholerae",       True),
        "ROU":    ("Rougeole",                     "Infectieuse",       "Paramyxovirus",         True),
    }
    for code, (nom, cat, agent, declarable) in details.items():
        maladies.append({
            "code_maladie": code,
            "nom_maladie": nom,
            "categorie": cat,
            "agent_pathogene": agent,
            "declaration_obligatoire": "Oui" if declarable else "Non",
            "seuil_alerte_hebdo": random.randint(5, 50),
            "duree_moyenne_sejour_jours": round(random.uniform(2, 14), 1),
            "taux_letalite_ref_pct": round(random.uniform(0.5, 8.0), 2),
        })
    return maladies


# ──────────────────────────────────────────────
# 3. Personnel médical (50)
# ──────────────────────────────────────────────

def generer_personnel(structures):
    personnel = []
    ids_structures = [s["id_structure"] for s in structures]
    for i in range(1, 51):
        sexe = random.choice(["M", "F"])
        prenom = random.choice(PRENOMS_M if sexe == "M" else PRENOMS_F)
        nom = random.choice(NOMS)
        role = random.choice(ROLES)
        structure = random.choice(ids_structures)
        personnel.append({
            "id_personnel": f"PER{i:03d}",
            "nom": nom,
            "prenom": prenom,
            "sexe": sexe,
            "date_naissance": str_date(date_aleatoire(date(1965, 1, 1), date(1998, 12, 31))),
            "role": role,
            "specialite": random.choice(SPECIALITES),
            "id_structure": structure,
            "date_embauche": str_date(date_aleatoire(date(2000, 1, 1), date(2022, 12, 31))),
            "statut": random.choice(["Actif", "Actif", "Actif", "Congé", "Formation"]),
            "telephone": f"+242 06{random.randint(1000000, 9999999)}",
        })
    return personnel


# ──────────────────────────────────────────────
# 4. Médicaments (50)
# ──────────────────────────────────────────────

def generer_medicaments():
    medicaments = []
    for ref in MEDICAMENTS_REF:
        code, nom, classe, forme = ref
        medicaments.append({
            "code_medicament": code,
            "nom_medicament": nom,
            "classe_therapeutique": classe,
            "forme_galenique": forme,
            "dosage": nom.split()[-1] if any(c.isdigit() for c in nom) else "Variable",
            "prix_unitaire_fcfa": random.randint(50, 5000),
            "stock_minimum_alerte": random.randint(50, 500),
            "fournisseur": random.choice(["ONAPHARM", "LMI Congo", "CAMPC", "Importation directe"]),
        })
    return medicaments


# ──────────────────────────────────────────────
# 5. Patients (300)
# ──────────────────────────────────────────────

def generer_patients(structures):
    patients = []
    ids_structures = [s["id_structure"] for s in structures]
    for i in range(1, 301):
        sexe = random.choice(["M", "F"])
        prenom = random.choice(PRENOMS_M if sexe == "M" else PRENOMS_F)
        nom = random.choice(NOMS)
        age = random.randint(0, 85)
        patients.append({
            "id_patient": f"PAT{i:04d}",
            "nom": nom,
            "prenom": prenom,
            "sexe": sexe,
            "date_naissance": str_date(date(2025, 1, 1) - timedelta(days=age * 365 + random.randint(0, 364))),
            "ville_residence": random.choice(VILLES),
            "id_structure_reference": random.choice(ids_structures),
            "groupe_sanguin": random.choice(["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]),
            "assurance": random.choice(["Aucune", "Aucune", "CAMU", "CNSS", "Mutuelle"]),
            "contact_urgence": f"+242 05{random.randint(1000000, 9999999)}",
            "date_enregistrement": str_date(date_aleatoire(date(2024, 1, 1), date(2025, 12, 31))),
        })
    return patients


# ──────────────────────────────────────────────
# 6. Consultations (800)
# ──────────────────────────────────────────────

def generer_consultations(patients, structures, personnel, maladies):
    consultations = []
    ids_patients = [p["id_patient"] for p in patients]
    ids_structures = [s["id_structure"] for s in structures]
    ids_medecins = [p["id_personnel"] for p in personnel
                    if p["role"] in ["Médecin généraliste", "Pédiatre", "Gynécologue",
                                     "Chirurgien(ne)", "Cardiologue"]]
    codes_maladies = [m["code_maladie"] for m in maladies]

    # Pondérations pathologies (paludisme dominant)
    poids = [30, 15, 12, 8, 6, 4, 4, 5, 6, 3, 2, 2, 1, 1, 1]
    total_poids = sum(poids)
    proba = [p / total_poids for p in poids]

    for i in range(1, 801):
        dt_admission = date_aleatoire(date(2024, 1, 1), date(2025, 11, 30))
        sejour = random.randint(1, 21)
        dt_sortie_obj = dt_admission + timedelta(days=sejour)
        dt_sortie = dt_sortie_obj if dt_sortie_obj <= date(2025, 12, 31) else None

        # Sélection pathologie pondérée
        r = random.random()
        cumul = 0.0
        code_mal = codes_maladies[0]
        for idx, p in enumerate(proba):
            cumul += p
            if r <= cumul:
                code_mal = codes_maladies[idx]
                break

        issue = random.choices(
            ["Guérison", "Amélioration", "Transfert", "Décès", "Sortie contre avis médical"],
            weights=[60, 20, 8, 5, 7]
        )[0]

        consultations.append({
            "id_consultation": f"CONS{i:04d}",
            "id_patient": random.choice(ids_patients),
            "id_structure": random.choice(ids_structures),
            "id_medecin": random.choice(ids_medecins) if ids_medecins else "PER001",
            "code_maladie": code_mal,
            "date_admission": str_date(dt_admission),
            "date_sortie": str_date(dt_sortie) if dt_sortie else "",
            "duree_sejour_jours": sejour if dt_sortie else "",
            "mode_admission": random.choice(["Urgence", "Urgence", "Programmé", "Référence"]),
            "type_consultation": random.choice(["Hospitalisation", "Hospitalisation", "Ambulatoire", "Urgence"]),
            "issue": issue if dt_sortie else "En cours",
            "cout_fcfa": random.randint(2000, 150000),
            "observations": "",
        })
    return consultations


# ──────────────────────────────────────────────
# 7. Stocks médicaments (historique mensuel)
# ──────────────────────────────────────────────

def generer_stocks(medicaments, structures):
    stocks = []
    codes_med = [m["code_medicament"] for m in medicaments]
    ids_structures = [s["id_structure"] for s in structures]
    stock_id = 1

    # 24 mois (jan 2024 - déc 2025) x 50 médicaments x 15 structures = trop grand
    # On génère un sous-ensemble : toutes structures x tous médicaments x 24 mois
    # mais on prend seulement les 10 principaux médicaments pour garder la taille raisonnable
    top_meds = codes_med[:20]

    for id_s in ids_structures:
        for code_m in top_meds:
            stock_actuel = random.randint(100, 2000)
            for mois in range(1, 25):
                annee = 2024 if mois <= 12 else 2025
                m = mois if mois <= 12 else mois - 12
                date_releve = date(annee, m, 1)
                entree = random.randint(0, 500)
                sortie = random.randint(0, min(stock_actuel + entree, 400))
                stock_fin = stock_actuel + entree - sortie
                med_obj = next((med for med in medicaments if med["code_medicament"] == code_m), {})
                seuil = int(med_obj.get("stock_minimum_alerte", 100))
                stocks.append({
                    "id_stock": f"STK{stock_id:05d}",
                    "id_structure": id_s,
                    "code_medicament": code_m,
                    "date_releve": str_date(date_releve),
                    "stock_debut_mois": stock_actuel,
                    "entrees_mois": entree,
                    "sorties_mois": sortie,
                    "stock_fin_mois": stock_fin,
                    "seuil_alerte": seuil,
                    "statut_stock": "Critique" if stock_fin < seuil else
                                   "Faible" if stock_fin < seuil * 1.5 else "Normal",
                })
                stock_actuel = stock_fin
                stock_id += 1
    return stocks


# ──────────────────────────────────────────────
# Écriture CSV
# ──────────────────────────────────────────────

def ecrire_csv(nom_fichier: str, donnees: list, entetes: list):
    chemin = os.path.join(OUTPUT_DIR, nom_fichier)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=entetes)
        writer.writeheader()
        writer.writerows(donnees)
    print(f"  OK {nom_fichier} - {len(donnees)} lignes")


def main():
    print("=== Generation des donnees fictives (sante publique Congo) ===\n")

    structures = generer_structures()
    ecrire_csv("structures_sante.csv", structures, list(structures[0].keys()))

    maladies = generer_maladies()
    ecrire_csv("maladies.csv", maladies, list(maladies[0].keys()))

    personnel = generer_personnel(structures)
    ecrire_csv("personnel_medical.csv", personnel, list(personnel[0].keys()))

    medicaments = generer_medicaments()
    ecrire_csv("medicaments.csv", medicaments, list(medicaments[0].keys()))

    patients = generer_patients(structures)
    ecrire_csv("patients.csv", patients, list(patients[0].keys()))

    consultations = generer_consultations(patients, structures, personnel, maladies)
    ecrire_csv("consultations.csv", consultations, list(consultations[0].keys()))

    stocks = generer_stocks(medicaments, structures)
    ecrire_csv("stocks_medicaments.csv", stocks, list(stocks[0].keys()))

    print("\n=== Generation terminee. Fichiers dans data/raw/ ===")


if __name__ == "__main__":
    main()
