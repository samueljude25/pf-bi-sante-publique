# Modèle de données Power BI — Schéma en étoile
## Projet : Dashboard de pilotage sanitaire | Congo

---

## Vue d'ensemble du modèle

Le modèle adopte un **schéma en étoile** (star schema) conforme aux bonnes pratiques Power BI.
Il est organisé autour de deux tables de faits et cinq tables de dimension.

```
                        ┌─────────────────────┐
                        │   DIM_Calendrier    │  ← Table calendrier calculée DAX
                        │  (table calculée)   │
                        └──────────┬──────────┘
                                   │ date_admission / date_releve
                 ┌─────────────────┼─────────────────┐
                 ▼                 ▼                 ▼
    ┌─────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │ FAIT_Consul-    │  │ DIM_Structures   │  │ FAIT_Stocks      │
    │ tations         │  │ _Sante           │  │ _Medicaments     │
    │                 │  │                  │  │                  │
    │ id_consultation │  │ id_structure     │  │ id_stock         │
    │ id_patient ─────┤  │ nom_structure    │  │ id_structure ────┤
    │ id_structure ───┼──┤ type_structure   │  │ code_medicament ─┤
    │ id_medecin ─────┤  │ ville / region   │  │ date_releve      │
    │ code_maladie ───┤  │ capacite_lits    │  │ stock_fin_mois   │
    │ date_admission  │  │ service_urgences │  │ statut_stock     │
    │ date_sortie     │  └──────────────────┘  └──────────────────┘
    │ duree_sejour    │            │                      │
    │ mode_admission  │            │                      │
    │ issue / cout    │  ┌─────────┴──────┐   ┌──────────┴───────┐
    └─────────────────┘  │ DIM_Personnel  │   │ DIM_Medicaments  │
             │           │ _Medical       │   │                  │
             │           │ id_personnel   │   │ code_medicament  │
    ┌────────┴────────┐  │ nom / prenom   │   │ nom_medicament   │
    │ DIM_Patients    │  │ role           │   │ classe_therap.   │
    │                 │  │ specialite     │   │ forme_galenique  │
    │ id_patient      │  │ statut         │   │ prix_unitaire    │
    │ nom / prenom    │  └────────────────┘   │ seuil_alerte     │
    │ sexe / age      │                       └──────────────────┘
    │ ville_residence │  ┌─────────────────┐
    │ assurance       │  │  DIM_Maladies   │
    └─────────────────┘  │                 │
                         │ code_maladie    │
                         │ nom_maladie     │
                         │ categorie       │
                         │ seuil_alerte    │
                         │ taux_letalite   │
                         │ dms_reference   │
                         └─────────────────┘
```

---

## Tables de faits

### FAIT_Consultations
Table principale du modèle — chaque ligne représente une consultation/hospitalisation.

| Colonne | Type | Description |
|---|---|---|
| id_consultation | Text (clé) | Identifiant unique |
| id_patient | Text | Clé étrangère → DIM_Patients |
| id_structure | Text | Clé étrangère → DIM_Structures |
| id_medecin | Text | Clé étrangère → DIM_Personnel |
| code_maladie | Text | Clé étrangère → DIM_Maladies |
| date_admission | Date | Clé → DIM_Calendrier |
| date_sortie | Date | Clé → DIM_Calendrier (2e relation inactive) |
| duree_sejour_jours | Entier | Durée calculée à la sortie |
| mode_admission | Text | Urgence / Programmé / Référence |
| type_consultation | Text | Hospitalisation / Ambulatoire / Urgence |
| issue | Text | Guérison / Décès / Transfert / En cours |
| cout_fcfa | Entier | Coût total en FCFA |

**Grain** : 1 ligne = 1 épisode de soins (admission → sortie)
**Volume** : 800 lignes (données démo) | Scalable à >100 000 en production

### FAIT_Stocks_Medicaments
Table des relevés mensuels de stock.

| Colonne | Type | Description |
|---|---|---|
| id_stock | Text (clé) | Identifiant unique |
| id_structure | Text | Clé étrangère → DIM_Structures |
| code_medicament | Text | Clé étrangère → DIM_Medicaments |
| date_releve | Date | Clé → DIM_Calendrier (1er du mois) |
| stock_debut_mois | Entier | Stock au 1er du mois |
| entrees_mois | Entier | Approvisionnements reçus |
| sorties_mois | Entier | Dispensations / consommations |
| stock_fin_mois | Entier | Stock calculé en fin de mois |
| seuil_alerte | Entier | Seuil de déclenchement alerte |
| statut_stock | Text | Normal / Faible / Critique |

**Grain** : 1 ligne = 1 médicament × 1 structure × 1 mois
**Volume** : 7 200 lignes (démo)

---

## Tables de dimension

### DIM_Calendrier (table calculée DAX)
Dimension temps commune aux deux tables de faits.

| Colonne | Type | Description |
|---|---|---|
| Date | Date (clé) | Clé primaire — chaque jour de 2024 à 2025 |
| Année | Entier | 2024 ou 2025 |
| Mois N° | Entier | 1 à 12 |
| Mois Libellé | Text | Janvier ... Décembre |
| Trimestre | Text | T1 ... T4 |
| Semaine | Entier | Numéro de semaine ISO |
| Jour Semaine | Text | Lundi ... Dimanche |
| Année-Mois | Text | Format YYYY-MM (utile pour tri) |

**Remarque** : activer la relation avec `date_sortie` comme relation inactive, puis l'utiliser via `USERELATIONSHIP()` dans les mesures DAX.

### DIM_Structures_Sante
| Colonne | Description |
|---|---|
| id_structure (clé) | Code unique |
| nom_structure | Dénomination officielle |
| type_structure | Hôpital / CSI / Dispensaire / Maternité |
| ville | Brazzaville, Pointe-Noire, Dolisie... |
| region | Département administratif |
| capacite_lits | Capacité totale lits |
| service_urgences | Oui / Non |
| latitude / longitude | Coordonnées GPS (pour carte Power BI) |

### DIM_Patients
| Colonne | Description |
|---|---|
| id_patient (clé) | Identifiant anonymisé |
| nom / prenom | Données fictives |
| sexe | M / F |
| date_naissance | Pour calcul de l'âge |
| ville_residence | Ville d'origine |
| assurance | Type de couverture maladie |

**Note** : créer une colonne calculée `Tranche_Age` et `Age` dans Power BI :
```dax
Age = DATEDIFF( patients[date_naissance], TODAY(), YEAR )
Tranche Age =
SWITCH( TRUE(),
    [Age] < 5,  "< 5 ans",
    [Age] < 15, "5-14 ans",
    [Age] < 30, "15-29 ans",
    [Age] < 60, "30-59 ans",
    "60 ans +"
)
```

### DIM_Maladies
| Colonne | Description |
|---|---|
| code_maladie (clé) | Code pathologie |
| nom_maladie | Libellé officiel |
| categorie | Infectieuse / Chronique / Traumatique / Nutritionnelle |
| declaration_obligatoire | Oui / Non (pour filtres de veille sanitaire) |
| seuil_alerte_hebdo | Seuil pour déclenchement alerte |
| taux_letalite_ref_pct | Référence OMS |
| duree_moyenne_sejour_jours | DMS de référence OMS |

### DIM_Personnel_Medical
| Colonne | Description |
|---|---|
| id_personnel (clé) | Code unique |
| nom / prenom | Données fictives |
| role | Médecin / Infirmier / Sage-femme... |
| specialite | Pédiatrie / Chirurgie... |
| statut | Actif / Congé / Formation |
| id_structure | Structure d'affectation principale |

### DIM_Medicaments
| Colonne | Description |
|---|---|
| code_medicament (clé) | Code unique |
| nom_medicament | Dénomination commune internationale |
| classe_therapeutique | Antipaludéen / Antibiotique... |
| forme_galenique | Comprimé / Injectable / Sachet... |
| prix_unitaire_fcfa | Pour calcul de la valeur des stocks |
| stock_minimum_alerte | Seuil d'alerte configurable |

---

## Relations du modèle

| Table source | Colonne source | Table cible | Colonne cible | Type | Cardinalité |
|---|---|---|---|---|---|
| FAIT_Consultations | date_admission | DIM_Calendrier | Date | Active | N:1 |
| FAIT_Consultations | date_sortie | DIM_Calendrier | Date | Inactive | N:1 |
| FAIT_Consultations | id_patient | DIM_Patients | id_patient | Active | N:1 |
| FAIT_Consultations | id_structure | DIM_Structures | id_structure | Active | N:1 |
| FAIT_Consultations | id_medecin | DIM_Personnel | id_personnel | Active | N:1 |
| FAIT_Consultations | code_maladie | DIM_Maladies | code_maladie | Active | N:1 |
| FAIT_Stocks | date_releve | DIM_Calendrier | Date | Active | N:1 |
| FAIT_Stocks | id_structure | DIM_Structures | id_structure | Active | N:1 |
| FAIT_Stocks | code_medicament | DIM_Medicaments | code_medicament | Active | N:1 |
| DIM_Personnel | id_structure | DIM_Structures | id_structure | Active | N:1 |
| DIM_Patients | id_structure_reference | DIM_Structures | id_structure | Active | N:1 |

---

## Paramètres et tables de configuration

Créer une table de paramètre `Seuils_Config` (entrée manuelle dans Power BI) :

| Paramètre | Valeur | Description |
|---|---|---|
| Seuil Mortalité Critique | 10 | % au-dessus duquel c'est critique |
| Seuil Mortalité Vigilance | 5 | % de vigilance |
| Seuil Occupation Surcharge | 100 | % de taux d'occupation |
| Seuil Occupation Optimal | 80 | % optimal OMS |
| Seuil Stock Critique | 1 | Multiplicateur du seuil d'alerte |
| Année de référence | 2025 | Année courante d'analyse |
