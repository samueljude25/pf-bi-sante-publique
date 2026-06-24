# Roadmap — Dashboard BI Santé Publique

## Vue d'ensemble

| Phase | Durée | Objectif |
|---|---|---|
| Phase 0 — Cadrage | 2 semaines | Audit données, définition indicateurs OMS |
| Phase 1 — Intégration données | 3 semaines | Connexion DHIS2, SQL, Excel |
| Phase 2 — Tableau de bord | 3 semaines | Power BI — flux, épidémio, ressources |
| Phase 3 — Prévisions | 2 semaines | Modèle Prophet, alertes |
| Phase 4 — Déploiement | 2 semaines | Formation, mise en production |

## Phase 0 — Cadrage (S1–S2)
- Cartographie des sources de données disponibles (DHIS2, registres, Excel)
- Audit qualité des données (exhaustivité, cohérence, fraîcheur)
- Définition des indicateurs avec l'épidémiologiste et la direction
- Validation des seuils d'alerte avec les normes OMS
- Accord sur les droits d'accès et la politique de confidentialité

## Phase 1 — Intégration des données (S3–S5)
- Connexion à l'API DHIS2 (authentification, extraction des datasets)
- Migration des données Excel (stocks, RH) vers PostgreSQL
- Connecteur API météo (ANAC)
- Construction du modèle dimensionnel en base
- Tests de qualité sur les données intégrées

## Phase 2 — Tableau de bord Power BI (S6–S8)
- Page 1 : Vue de synthèse (KPIs clés, alertes du jour)
- Page 2 : Flux patients (consultations, hospitalisations, DMS)
- Page 3 : Épidémiologie (incidences, carte, comparaisons)
- Page 4 : Ressources (stocks médicaments, personnel, équipements)
- Revue avec direction et épidémiologiste, ajustements

## Phase 3 — Prévisions et alertes (S9–S10)
- Développement modèle Prophet (prévision consultations + épidémies)
- Intégration des prévisions dans Power BI
- Configuration des alertes email automatiques
- Tests des seuils d'alerte sur données historiques

## Phase 4 — Déploiement (S11–S12)
- Formation équipe (direction, statisticien, épidémiologiste) — 3 jours
- Configuration Power BI Service (droits, actualisation automatique)
- Mise en production et monitoring des premières semaines
- Documentation et guide d'utilisation en français
- Rapport de remise du projet au Ministère de la Santé
