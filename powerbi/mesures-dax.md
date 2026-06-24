# Mesures DAX — Dashboard de pilotage sanitaire
## Projet : Santé Publique Congo | Samuel Jude Sendzi

Ce fichier documente les 35+ mesures DAX utilisées dans le rapport Power BI.
Les mesures sont organisées par thème et accompagnées de commentaires explicatifs.

---

## 1. Mesures de base — Comptages

```dax
// ─── Nombre total de consultations ───────────────────────────────────────────
Total Consultations =
COUNTROWS( consultations )

// ─── Nombre de patients distincts ────────────────────────────────────────────
Patients Distincts =
DISTINCTCOUNT( consultations[id_patient] )

// ─── Nombre de décès ──────────────────────────────────────────────────────────
Total Décès =
CALCULATE(
    COUNTROWS( consultations ),
    consultations[issue] = "Décès"
)

// ─── Nombre d'hospitalisations (hors ambulatoire) ────────────────────────────
Hospitalisations =
CALCULATE(
    COUNTROWS( consultations ),
    consultations[type_consultation] = "Hospitalisation"
)

// ─── Nombre d'urgences ───────────────────────────────────────────────────────
Admissions Urgence =
CALCULATE(
    COUNTROWS( consultations ),
    consultations[mode_admission] = "Urgence"
)

// ─── Consultations en cours (patients actuellement hospitalisés) ──────────────
Patients En Cours =
CALCULATE(
    COUNTROWS( consultations ),
    consultations[issue] = "En cours"
)
```

---

## 2. Indicateurs de mortalité

```dax
// ─── Taux de mortalité global (%) ────────────────────────────────────────────
// Formule : Décès / Consultations terminées × 100
Taux Mortalité % =
VAR ConsultationsTerminees =
    CALCULATE(
        COUNTROWS( consultations ),
        consultations[date_sortie] <> BLANK()
    )
RETURN
DIVIDE( [Total Décès], ConsultationsTerminees ) * 100

// ─── Taux de létalité par pathologie ─────────────────────────────────────────
// Utilise le contexte de filtre courant (par ex. filtré sur Paludisme)
Taux Létalité Pathologie % =
DIVIDE(
    CALCULATE( COUNTROWS(consultations), consultations[issue] = "Décès" ),
    CALCULATE( COUNTROWS(consultations), consultations[date_sortie] <> BLANK() )
) * 100

// ─── Écart taux mortalité vs référence OMS ────────────────────────────────────
Écart Mortalité vs OMS =
VAR TauxObservé   = [Taux Mortalité %]
VAR TauxRéférence = AVERAGE( maladies[taux_letalite_ref_pct] )
RETURN
TauxObservé - TauxRéférence

// ─── Mortalité pédiatrique (moins de 5 ans) ───────────────────────────────────
Mortalité Pédiatrique % =
VAR DécèsEnfants =
    CALCULATE(
        COUNTROWS( consultations ),
        consultations[issue] = "Décès",
        consultations[tranche_age] = "Moins de 5 ans"
    )
VAR CasEnfants =
    CALCULATE(
        COUNTROWS( consultations ),
        consultations[tranche_age] = "Moins de 5 ans",
        consultations[date_sortie] <> BLANK()
    )
RETURN
DIVIDE( DécèsEnfants, CasEnfants ) * 100
```

---

## 3. Indicateurs d'occupation et d'activité

```dax
// ─── Taux d'occupation des lits (%) ──────────────────────────────────────────
// Formule OMS : journées hosp / (capacité × jours période) × 100
Taux Occupation Lits % =
VAR JournéesHosp     = SUM( consultations[duree_sejour_jours] )
VAR CapacitéTotale   = SUMX(
    VALUES( structures_sante[id_structure] ),
    MAX( structures_sante[capacite_lits] ) * 30   -- approximation mensuelle
)
RETURN
DIVIDE( JournéesHosp, CapacitéTotale ) * 100

// ─── Durée Moyenne de Séjour (DMS) ───────────────────────────────────────────
Durée Moyenne Séjour (jours) =
CALCULATE(
    AVERAGE( consultations[duree_sejour_jours] ),
    consultations[date_sortie] <> BLANK()
)

// ─── Écart DMS vs référence OMS ───────────────────────────────────────────────
Écart DMS vs OMS (jours) =
[Durée Moyenne Séjour (jours)] - AVERAGE( maladies[duree_moyenne_sejour_jours] )

// ─── Rotation des lits (annuelle) ────────────────────────────────────────────
Rotation Lits =
DIVIDE(
    [Hospitalisations],
    MAX( structures_sante[capacite_lits] )
)

// ─── Taux de guérison (%) ────────────────────────────────────────────────────
Taux Guérison % =
DIVIDE(
    CALCULATE( COUNTROWS(consultations), consultations[issue] = "Guérison" ),
    CALCULATE( COUNTROWS(consultations), consultations[date_sortie] <> BLANK() )
) * 100
```

---

## 4. Indicateurs épidémiologiques

```dax
// ─── Incidence Paludisme (pour 10 000 habitants fictifs) ─────────────────────
Incidence Paludisme /10 000 =
VAR CasPaludisme =
    CALCULATE(
        COUNTROWS( consultations ),
        maladies[code_maladie] = "MAL"
    )
VAR PopulationRef = 500000   -- valeur de référence configurable
RETURN
DIVIDE( CasPaludisme, PopulationRef ) * 10000

// ─── Taux d'attaque hebdomadaire (alerte épidémique) ─────────────────────────
Taux Attaque Hebdo =
VAR CasMoisCourant  = [Total Consultations]
VAR CasHebdoEstimé  = CasMoisCourant / 4
VAR SeuilAlerte     = MAX( maladies[seuil_alerte_hebdo] )
RETURN
DIVIDE( CasHebdoEstimé, SeuilAlerte )

// ─── Flag alerte épidémique ───────────────────────────────────────────────────
Alerte Épidémique =
IF(
    [Taux Attaque Hebdo] >= 1,
    "ALERTE",
    IF( [Taux Attaque Hebdo] >= 0.75, "VIGILANCE", "Normal" )
)

// ─── Cas déclarés obligatoirement ────────────────────────────────────────────
Cas Déclaration Obligatoire =
CALCULATE(
    COUNTROWS( consultations ),
    maladies[declaration_obligatoire] = "Oui"
)
```

---

## 5. Évolution temporelle — Month over Month

```dax
// ─── Consultations mois précédent ────────────────────────────────────────────
Consultations Mois Précédent =
CALCULATE(
    [Total Consultations],
    DATEADD( 'Calendrier'[Date], -1, MONTH )
)

// ─── Évolution MoM (%) ───────────────────────────────────────────────────────
Évolution MoM % =
DIVIDE(
    [Total Consultations] - [Consultations Mois Précédent],
    [Consultations Mois Précédent]
) * 100

// ─── Consultations même mois année précédente (YoY) ──────────────────────────
Consultations N-1 =
CALCULATE(
    [Total Consultations],
    SAMEPERIODLASTYEAR( 'Calendrier'[Date] )
)

// ─── Évolution YoY (%) ───────────────────────────────────────────────────────
Évolution YoY % =
DIVIDE(
    [Total Consultations] - [Consultations N-1],
    [Consultations N-1]
) * 100

// ─── Cumul depuis le début de l'année (YTD) ──────────────────────────────────
Consultations YTD =
CALCULATE(
    [Total Consultations],
    DATESYTD( 'Calendrier'[Date] )
)

// ─── Décès YTD ───────────────────────────────────────────────────────────────
Décès YTD =
CALCULATE(
    [Total Décès],
    DATESYTD( 'Calendrier'[Date] )
)
```

---

## 6. Stocks et médicaments

```dax
// ─── Nombre de références en stock critique ───────────────────────────────────
Alertes Stock Critique =
CALCULATE(
    COUNTROWS( stocks_medicaments ),
    stocks_medicaments[statut_stock] = "Critique"
)

// ─── Nombre de références en stock faible ─────────────────────────────────────
Alertes Stock Faible =
CALCULATE(
    COUNTROWS( stocks_medicaments ),
    stocks_medicaments[statut_stock] = "Faible"
)

// ─── Taux de disponibilité médicaments (%) ────────────────────────────────────
// Proportion de références au-dessus du seuil d'alerte
Taux Disponibilité Médicaments % =
VAR TotalRéférences = COUNTROWS( stocks_medicaments )
VAR RéférencesNormales =
    CALCULATE(
        COUNTROWS( stocks_medicaments ),
        stocks_medicaments[statut_stock] = "Normal"
    )
RETURN
DIVIDE( RéférencesNormales, TotalRéférences ) * 100

// ─── Valeur totale des stocks (FCFA) ─────────────────────────────────────────
Valeur Stocks FCFA =
SUMX(
    stocks_medicaments,
    stocks_medicaments[stock_fin_mois] * RELATED( medicaments[prix_unitaire_fcfa] )
)

// ─── Jours de couverture moyen ────────────────────────────────────────────────
Jours Couverture Moyen =
AVERAGEX(
    stocks_medicaments,
    DIVIDE(
        stocks_medicaments[stock_fin_mois],
        DIVIDE( stocks_medicaments[sorties_mois], 30 )
    )
)
```

---

## 7. Ressources humaines

```dax
// ─── Nombre de personnel actif ───────────────────────────────────────────────
Personnel Actif =
CALCULATE(
    COUNTROWS( personnel_medical ),
    personnel_medical[statut] = "Actif"
)

// ─── Ratio patients par médecin ───────────────────────────────────────────────
Ratio Patients / Médecin =
VAR NbMédecins =
    CALCULATE(
        COUNTROWS( personnel_medical ),
        personnel_medical[role] IN {"Médecin généraliste", "Pédiatre",
                                     "Gynécologue", "Chirurgien(ne)", "Cardiologue"},
        personnel_medical[statut] = "Actif"
    )
RETURN
DIVIDE( [Total Consultations], NbMédecins )

// ─── Nombre d'infirmiers actifs ───────────────────────────────────────────────
Infirmiers Actifs =
CALCULATE(
    COUNTROWS( personnel_medical ),
    SEARCH( "Infirmier", personnel_medical[role], 1, 0 ) > 0,
    personnel_medical[statut] = "Actif"
)
```

---

## 8. Prévisions (J+7)

```dax
// ─── Prévision admissions J+7 (moyenne mobile 7 jours) ───────────────────────
Prévision Admissions J+7 =
VAR MoyMobile7j =
    CALCULATE(
        AVERAGEX(
            DATESINPERIOD( 'Calendrier'[Date], MAX('Calendrier'[Date]), -7, DAY ),
            [Total Consultations]
        )
    )
RETURN
ROUND( MoyMobile7j, 0 )

// ─── Intervalle de confiance bas (prévision - 10%) ───────────────────────────
Prévision IC Bas =
[Prévision Admissions J+7] * 0.90

// ─── Intervalle de confiance haut (prévision + 10%) ──────────────────────────
Prévision IC Haut =
[Prévision Admissions J+7] * 1.10
```

---

## 9. Mesures de formatage et d'affichage

```dax
// ─── Indicateur couleur taux mortalité (pour formatage conditionnel) ──────────
Couleur Mortalité =
SWITCH(
    TRUE(),
    [Taux Mortalité %] > 10, "#C00000",   -- Rouge foncé : critique
    [Taux Mortalité %] > 5,  "#FF6B6B",   -- Rouge : élevé
    [Taux Mortalité %] > 2,  "#FFA500",   -- Orange : vigilance
    "#70AD47"                              -- Vert : acceptable
)

// ─── Texte alerte stock (pour carte KPI) ──────────────────────────────────────
Texte Alerte Stock =
VAR NbCritiques = [Alertes Stock Critique]
RETURN
IF(
    NbCritiques > 0,
    FORMAT( NbCritiques, "0" ) & " médicament(s) en rupture critique",
    "Stocks normaux"
)

// ─── Label évolution MoM (flèche + %) ────────────────────────────────────────
Label Évolution MoM =
VAR Evo = [Évolution MoM %]
RETURN
IF(
    Evo > 0,
    "▲ " & FORMAT( Evo, "0.0" ) & " %",
    "▼ " & FORMAT( ABS(Evo), "0.0" ) & " %"
)
```

---

## Table Calendrier DAX (référence)

```dax
// ─── Table Calendrier (à créer en tant que table calculée) ───────────────────
Calendrier =
ADDCOLUMNS(
    CALENDAR( DATE(2024, 1, 1), DATE(2025, 12, 31) ),
    "Année",       YEAR([Date]),
    "Mois N°",     MONTH([Date]),
    "Mois Libellé", FORMAT([Date], "MMMM"),
    "Trimestre",   "T" & QUARTER([Date]),
    "Semaine",     WEEKNUM([Date], 2),
    "Jour Semaine", FORMAT([Date], "dddd"),
    "Année-Mois",  FORMAT([Date], "YYYY-MM"),
    "Année-Trim",  FORMAT([Date], "YYYY") & "-T" & QUARTER([Date])
)
```
