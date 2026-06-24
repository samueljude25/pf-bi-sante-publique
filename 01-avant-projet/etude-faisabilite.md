# Étude de faisabilité — Dashboard BI Santé Publique

## Faisabilité technique

### Sources de données
| Source | Disponibilité | Type |
|---|---|---|
| Registre des consultations (DHIS2 ou local) | Oui | Base de données |
| Registres d'hospitalisation | Oui (Excel/papier) | Fichiers |
| Stocks médicaments | Partiel | Excel |
| Données météo (ANAC Congo) | Oui | API / CSV |
| Données épidémio OMS AFRO | Oui | API publique |

DHIS2 (District Health Information Software 2) est le standard de l'OMS pour la collecte de données sanitaires en Afrique. S'il est déjà déployé dans la structure, l'intégration Power BI est directe via son API REST.

### Infrastructure
- Serveur ou ordinateur dédié pour Power BI Gateway (si données on-premise)
- Connexion Internet stable pour Power BI Service
- Licences Power BI Pro pour les utilisateurs de diffusion

**Verdict technique : FAISABLE**

## Faisabilité organisationnelle

Le statisticien de la structure peut assumer le rôle de référent data. Une formation Power BI de 2 à 3 jours lui permettra de maintenir le tableau de bord de façon autonome. La direction est partie prenante car le projet améliore directement ses capacités de pilotage et ses reportings vers le Ministère.

**Verdict organisationnel : FAISABLE**

## Faisabilité financière

| Poste | Coût (FCFA) |
|---|---|
| Prestation consultant BI (45 jours) | 4 500 000 |
| Licences Power BI Pro (3 utilisateurs) | 1 080 000 |
| Formation statisticien + direction (3 jours) | 450 000 |
| Infrastructure (serveur ou Cloud) | 600 000 |
| **Total** | **6 630 000** |

Financement possible via : budget Ministère de la Santé, fonds OMS/UNICEF, projets de modernisation des systèmes d'information sanitaires (PNDS).

**Verdict financier : VIABLE (avec cofinancement probable)**
