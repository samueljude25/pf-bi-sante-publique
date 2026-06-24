# Cahier des charges — Dashboard BI Santé Publique

## 1. Objet
Conception et déploiement d'un tableau de bord de pilotage sanitaire pour une structure de santé publique en Afrique centrale, couvrant les flux patients, les indicateurs épidémiologiques, la disponibilité des ressources et les prévisions de charge.

## 2. Indicateurs et KPIs

### Flux patients (opérationnel)
| Indicateur | Calcul | Cible / Alerte |
|---|---|---|
| Consultations/jour | COUNT(consultations) | Alerte si > 150% de la moyenne |
| Taux d'occupation lits | Lits occupés / Lits disponibles | Alerte si > 85% |
| Durée moyenne de séjour | AVG(durée_hospitalisation) | Suivi tendance |
| Taux de référencement | Patients référés / Total | Suivi tendance |

### Épidémiologiques
| Indicateur | Calcul | Alerte |
|---|---|---|
| Incidence hebdomadaire paludisme | Cas confirmés / 1000 habitants | Si > seuil épidémique |
| Taux positivité TDR | Tests positifs / Tests réalisés | Si > 30% |
| Cas de diarrhée aiguë | COUNT(diagnostics = diarrhée) | Si variation > +50% S-1 |
| Mortalité intra-hospitalière | Décès / Admissions | Suivi mensuel |

### Ressources
| Indicateur | Source | Alerte |
|---|---|---|
| Stock médicaments essentiels | Pharmacie | Si < 7 jours de stock |
| Disponibilité personnels | Planning | Si < 80% de l'effectif nominal |

## 3. Exigences fonctionnelles

### Navigation et filtres
- Filtres par service (urgences, pédiatrie, maternité, médecine interne)
- Filtres temporels (semaine, mois, trimestre, année)
- Vue carte géographique des cas par quartier (si données GPS disponibles)
- Drill-down : vue globale → vue service → vue diagnostic

### Alertes automatiques
- Email automatique si seuil épidémique atteint
- Alerte rupture de stock médicaments
- Rapport hebdomadaire automatique pour la direction

### Prévisions
- Prévision consultations à J+7 (modèle Prophet ou moyenne mobile pondérée)
- Prévision saisonnière paludisme basée sur données historiques + pluviométrie

## 4. Sécurité et confidentialité
- Données agrégées uniquement — aucune donnée nominative dans le tableau de bord
- Accès par rôle : direction, épidémiologiste, statisticien, Ministère (lecture seule)
- Journalisation des accès
- Chiffrement des connexions (HTTPS)

## 5. Livrables
- Modèle de données et connecteurs sources
- Tableau de bord Power BI (4 pages minimum)
- Script Python de prévision (Prophet)
- Documentation technique et guide d'utilisation
- Formation équipe (3 jours)
- Rapport de cadrage et d'audit des données sources
