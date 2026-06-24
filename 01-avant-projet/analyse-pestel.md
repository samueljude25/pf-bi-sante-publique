# Analyse PESTEL — Dashboard BI Santé Publique (Afrique centrale)

## Politique
La santé publique est une priorité nationale dans tous les pays de la CEMAC. Les Plans Nationaux de Développement Sanitaire (PNDS) incluent des axes de modernisation des systèmes d'information sanitaires. Le Ministère de la Santé du Congo a des obligations de reporting vers l'OMS-AFRO, ce qui crée une demande structurelle pour des outils de collecte et d'analyse de données sanitaires. Les organisations internationales (OMS, UNICEF, MSF) sont des parties prenantes actives qui peuvent cofinancer ce type de projet.

## Économique
Les structures de santé publique opèrent sous contrainte budgétaire sévère. Les solutions open source (DHIS2 pour la collecte, Power BI avec licence nonprofit disponible pour les ONG) permettent de maîtriser les coûts. La charge de morbidité élevée (paludisme, maladies tropicales négligées) génère des coûts économiques importants que la prévention et la surveillance précoce peuvent réduire. Les investissements en systèmes d'information sanitaires ont un ROI démontré par des études OMS.

## Social
La confiance de la population dans le système de santé est fragilisée par des années de sous-investissement. Un système de transparence sur les indicateurs sanitaires peut contribuer à restaurer cette confiance si les données sont rendues accessibles (tableaux de bord publics). La stigmatisation de certaines maladies (VIH/SIDA, tuberculose) impose une anonymisation stricte des données individuelles.

## Technologique
DHIS2, développé par l'Université d'Oslo, est déployé dans 73 pays dont la majorité des pays africains. Son API REST standardisée facilite l'intégration avec des outils BI. Prophet (Facebook) permet de faire des prévisions de séries temporelles sanitaires avec peu de données historiques — adapté aux contextes à données limitées. Les smartphones permettent la saisie mobile des données directement depuis les centres de santé périphériques.

## Environnemental
Le changement climatique affecte directement la santé publique en Afrique centrale : augmentation des zones inondables favorisant la prolifération des moustiques (paludisme, dengue), allongement des saisons des pluies, stress hydrique. Le tableau de bord doit intégrer des données météorologiques et climatiques comme co-variables des indicateurs épidémiques.

## Légal
Les données de santé sont soumises au secret médical. En l'absence de loi nationale spécifique au Congo, le code de déontologie médicale et les normes OMS s'appliquent. Toute donnée individuelle dans le tableau de bord doit être agrégée (pas de données patient nominatives). Le partage des données avec les partenaires (ONG, bailleurs) nécessite des accords de partage formalisés définissant les droits d'accès et les usages autorisés.
