-- =============================================================================
-- evolution_pathologies.sql
-- KPI : Évolution temporelle des pathologies — tendances épidémiques
-- Top pathologies, saisonnalité, comparaison annuelle
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

-- ── 1. Top 10 pathologies sur la période complète ────────────────────────────
SELECT
    m.nom_maladie,
    m.categorie,
    m.declaration_obligatoire,
    COUNT(c.id_consultation)                            AS total_cas,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(c.id_consultation) * 100, 2
    )                                                   AS taux_letalite_pct,
    ROUND(COUNT(c.id_consultation) / (
        SELECT COUNT(*) FROM consultations
    ) * 100, 1)                                         AS part_dans_total_pct
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
GROUP BY m.code_maladie, m.nom_maladie, m.categorie, m.declaration_obligatoire
ORDER BY total_cas DESC
LIMIT 10;


-- ── 2. Évolution mensuelle par pathologie (2024-2025) ────────────────────────
SELECT
    DATE_FORMAT(c.date_admission, '%Y-%m') AS annee_mois,
    YEAR(c.date_admission)                 AS annee,
    MONTH(c.date_admission)                AS mois,
    m.nom_maladie,
    m.categorie,
    COUNT(*)                               AS nb_cas,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE c.date_admission BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY DATE_FORMAT(c.date_admission, '%Y-%m'),
         YEAR(c.date_admission), MONTH(c.date_admission),
         m.code_maladie, m.nom_maladie, m.categorie
ORDER BY annee_mois, nb_cas DESC;


-- ── 3. Comparaison annuelle 2024 vs 2025 par pathologie ─────────────────────
SELECT
    m.nom_maladie,
    SUM(CASE WHEN YEAR(c.date_admission) = 2024 THEN 1 ELSE 0 END) AS cas_2024,
    SUM(CASE WHEN YEAR(c.date_admission) = 2025 THEN 1 ELSE 0 END) AS cas_2025,
    ROUND(
        (SUM(CASE WHEN YEAR(c.date_admission) = 2025 THEN 1 ELSE 0 END)
         - SUM(CASE WHEN YEAR(c.date_admission) = 2024 THEN 1 ELSE 0 END))
        / NULLIF(SUM(CASE WHEN YEAR(c.date_admission) = 2024 THEN 1 ELSE 0 END), 0)
        * 100, 1
    )                                                               AS evolution_pct,
    CASE
        WHEN SUM(CASE WHEN YEAR(c.date_admission) = 2025 THEN 1 ELSE 0 END)
             > SUM(CASE WHEN YEAR(c.date_admission) = 2024 THEN 1 ELSE 0 END) * 1.2
             THEN 'Forte hausse (+20%)'
        WHEN SUM(CASE WHEN YEAR(c.date_admission) = 2025 THEN 1 ELSE 0 END)
             > SUM(CASE WHEN YEAR(c.date_admission) = 2024 THEN 1 ELSE 0 END)
             THEN 'Hausse modérée'
        WHEN SUM(CASE WHEN YEAR(c.date_admission) = 2025 THEN 1 ELSE 0 END)
             < SUM(CASE WHEN YEAR(c.date_admission) = 2024 THEN 1 ELSE 0 END) * 0.8
             THEN 'Forte baisse (-20%)'
        ELSE 'Stable'
    END                                                             AS tendance
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE YEAR(c.date_admission) IN (2024, 2025)
GROUP BY m.code_maladie, m.nom_maladie
ORDER BY cas_2025 DESC;


-- ── 4. Analyse de la saisonnalité (mois moyen sur 2 ans) ─────────────────────
SELECT
    MONTH(c.date_admission)   AS mois_numero,
    CASE MONTH(c.date_admission)
        WHEN 1  THEN 'Janvier'   WHEN 2  THEN 'Février'  WHEN 3  THEN 'Mars'
        WHEN 4  THEN 'Avril'     WHEN 5  THEN 'Mai'       WHEN 6  THEN 'Juin'
        WHEN 7  THEN 'Juillet'   WHEN 8  THEN 'Août'      WHEN 9  THEN 'Septembre'
        WHEN 10 THEN 'Octobre'   WHEN 11 THEN 'Novembre'  WHEN 12 THEN 'Décembre'
    END                       AS mois_libelle,
    m.nom_maladie,
    COUNT(*)                  AS total_cas_2ans,
    ROUND(COUNT(*) / 2, 0)   AS moy_annuelle_cas
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE c.date_admission BETWEEN '2024-01-01' AND '2025-12-31'
  AND m.code_maladie IN ('MAL', 'DIA', 'IRA')  -- Les 3 principales pathologies
GROUP BY MONTH(c.date_admission), m.code_maladie, m.nom_maladie
ORDER BY m.nom_maladie, mois_numero;


-- ── 5. Top pathologies par région (carte épidémiologique) ────────────────────
SELECT
    s.region,
    m.nom_maladie,
    COUNT(c.id_consultation)   AS nb_cas,
    ROW_NUMBER() OVER (
        PARTITION BY s.region
        ORDER BY COUNT(c.id_consultation) DESC
    )                          AS rang_dans_region
FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
JOIN maladies m ON c.code_maladie = m.code_maladie
GROUP BY s.region, m.code_maladie, m.nom_maladie
HAVING rang_dans_region <= 3  -- Top 3 par région
ORDER BY s.region, nb_cas DESC;


-- ── 6. Incidence estimée (taux pour 10 000 habitants fictifs) ─────────────────
-- Population de référence par région (estimations fictives)
WITH pop_reference AS (
    SELECT 'Brazzaville'  AS region, 2000000 AS population
    UNION ALL SELECT 'Kouilou',     1100000
    UNION ALL SELECT 'Niari',        250000
    UNION ALL SELECT 'Cuvette',      180000
    UNION ALL SELECT 'Likouala',     130000
    UNION ALL SELECT 'Sangha',        95000
    UNION ALL SELECT 'Lékoumou',      80000
    UNION ALL SELECT 'Pool',         140000
    UNION ALL SELECT 'Bouenza',      200000
),
cas_par_region AS (
    SELECT
        s.region,
        m.nom_maladie,
        YEAR(c.date_admission)     AS annee,
        COUNT(*)                   AS nb_cas
    FROM consultations c
    JOIN structures_sante s ON c.id_structure = s.id_structure
    JOIN maladies m ON c.code_maladie = m.code_maladie
    GROUP BY s.region, m.code_maladie, m.nom_maladie, YEAR(c.date_admission)
)
SELECT
    cr.region,
    cr.nom_maladie,
    cr.annee,
    cr.nb_cas,
    pr.population,
    ROUND(cr.nb_cas / pr.population * 10000, 2) AS taux_incidence_pour_10000
FROM cas_par_region cr
LEFT JOIN pop_reference pr ON cr.region = pr.region
WHERE cr.annee = 2025
ORDER BY taux_incidence_pour_10000 DESC;
