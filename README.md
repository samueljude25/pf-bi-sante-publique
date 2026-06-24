# Dashboard BI — Pilotage Sanitaire (Afrique centrale)

**Portfolio de compétences — Samuel Jude Sendzi, Chef de Projet Digital & Consultant SI**

---

## Présentation du projet

Ce projet présente la conception d'un **tableau de bord de pilotage sanitaire** pour une structure de santé publique en Afrique centrale. Il couvre le suivi des flux patients, les indicateurs épidémiologiques, les alertes sanitaires et les prévisions de charge pour une meilleure allocation des ressources.

---

## Contexte métier

Les structures de santé publique en Afrique centrale font face à des défis complexes : flux de patients imprévisibles, épidémies saisonnières (paludisme, choléra, dengue), pénurie de personnel qualifié et équipements insuffisants. La décision repose trop souvent sur l'intuition des responsables, faute d'outils de pilotage adaptés.

Ce tableau de bord vise à donner aux directeurs de structures, aux épidémiologistes et aux décideurs publics une vision claire, actualisée et prévisionnelle de l'activité sanitaire.

---

## Stack technique

| Composant | Technologie |
|---|---|
| Visualisation | Power BI Desktop + Power BI Service |
| Données épidémiologiques | API REST (DHIS2 — standard OMS) |
| Données patients | SQL Server / MySQL |
| Prévisions | Python (Prophet / Scikit-learn) |
| Alertes | Power BI + emails automatiques |

---

## Indicateurs couverts

### Flux patients
- Nombre de consultations par jour / semaine / mois
- Taux d'occupation des lits (hospitalisations)
- Durée moyenne de séjour
- Répartition par service (urgences, maternité, pédiatrie, médecine interne)

### Épidémiologiques
- Incidence des pathologies prioritaires (paludisme, diarrhée, IRA)
- Cartographie des cas par quartier et arrondissement
- Détection d'anomalies (pic anormal de cas)
- Comparaison semaine / semaine précédente / même semaine N-1

### Ressources
- Disponibilité des médicaments essentiels (alertes rupture de stock)
- Taux d'occupation du personnel soignant
- Fonctionnement des équipements critiques

### Prévisions
- Prévision de la charge patients à J+7 et J+30
- Anticipation des pics épidémiques (saison des pluies, événements)

---

## Structure du dépôt

```
01-avant-projet/
   etude-opportunite.md
   etude-faisabilite.md
   analyse-swot.md
   analyse-pestel.md

02-cahier-des-charges/
   cahier-des-charges.md

03-conception/
   architecture-technique.md
   stack-technologique.md

04-roadmap/
   phases-projet.md
```
