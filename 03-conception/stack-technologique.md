# Stack technologique — Dashboard BI Santé Publique

## DHIS2
Standard OMS de collecte des données sanitaires, déployé dans 73 pays dont la plupart des pays africains. Son API REST permet d'extraire des indicateurs sanitaires standardisés directement dans Power BI ou Python. Coût : open source.

## Power BI
Solution de visualisation retenue pour sa capacité à connecter des sources hétérogènes (DHIS2 via connecteur web, SQL Server, Excel), à implémenter des alertes email automatiques et à déployer des rapports mobiles (application Power BI Mobile pour les médecins de terrain).

## Python + Prophet
Prophet est l'outil de prévision de séries temporelles développé par Meta, adapté aux données saisonnières avec des effets de jours fériés. Il fonctionne avec peu de données historiques (12 mois suffisent) et gère automatiquement les tendances, la saisonnalité hebdomadaire et annuelle.

## PostgreSQL
Base analytique centrale hébergeant les données normalisées issues de DHIS2, des registres locaux et des fichiers Excel. Sert de source unique pour Power BI.

## API REST (ANAC, OMS-AFRO)
- ANAC Congo (Agence Nationale de l'Aviation Civile) : données météorologiques corrélées aux épidémies vectorielles
- OMS AFRO : données de référence pour les seuils épidémiques régionaux

## Comparatif outils de prévision

| Outil | Adapté données sanitaires | Complexité | Disponible open source |
|---|---|---|---|
| **Prophet** | Très bon | Faible | Oui |
| ARIMA/SARIMA | Bon | Élevée | Oui |
| LSTM (Deep Learning) | Bon | Très élevée | Oui |
| Holt-Winters | Moyen | Moyenne | Oui |

Prophet est retenu pour sa facilité d'utilisation et ses bons résultats sur des séries sanitaires saisonnières avec données manquantes.
