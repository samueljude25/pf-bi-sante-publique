-- =============================================================================
-- taux_occupation.sql
-- KPI : Taux d'occupation des lits hospitaliers par structure et période
-- Référence OMS : taux optimal entre 80% et 90%
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

-- ── 1. Taux d'occupation mensuel par structure ────────────────────────────────
SELECT
    s.nom_structure,
    s.type_structure,
    s.ville,
    s.capacite_lits,
    DATE_FORMAT(c.date_admission, '%Y-%m') AS annee_mois,

    -- Nombre de journées d'hospitalisation dans le mois
    SUM(LEAST(
        COALESCE(c.duree_sejour_jours, DATEDIFF(CURDATE(), c.date_admission)),
        DAY(LAST_DAY(c.date_admission))
    ))                                     AS journees_hosp,

    -- Capacité totale du mois = lits × jours du mois
    s.capacite_lits * DAY(LAST_DAY(c.date_admission)) AS capacite_totale_journees,

    -- Taux d'occupation
    ROUND(
        SUM(LEAST(
            COALESCE(c.duree_sejour_jours, DATEDIFF(CURDATE(), c.date_admission)),
            DAY(LAST_DAY(c.date_admission))
        ))
        / (s.capacite_lits * DAY(LAST_DAY(c.date_admission)))
        * 100, 1
    )                                      AS taux_occupation_pct,

    -- Niveau OMS
    CASE
        WHEN ROUND(SUM(LEAST(COALESCE(c.duree_sejour_jours, DATEDIFF(CURDATE(), c.date_admission)),
                             DAY(LAST_DAY(c.date_admission))))
                   / (s.capacite_lits * DAY(LAST_DAY(c.date_admission))) * 100, 1) > 100
             THEN 'Surcharge'
        WHEN ROUND(SUM(LEAST(COALESCE(c.duree_sejour_jours, DATEDIFF(CURDATE(), c.date_admission)),
                             DAY(LAST_DAY(c.date_admission))))
                   / (s.capacite_lits * DAY(LAST_DAY(c.date_admission))) * 100, 1) >= 80
             THEN 'Optimal'
        WHEN ROUND(SUM(LEAST(COALESCE(c.duree_sejour_jours, DATEDIFF(CURDATE(), c.date_admission)),
                             DAY(LAST_DAY(c.date_admission))))
                   / (s.capacite_lits * DAY(LAST_DAY(c.date_admission))) * 100, 1) >= 50
             THEN 'Sous-charge'
        ELSE 'Très faible'
    END                                    AS niveau_oms

FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
WHERE c.type_consultation = 'Hospitalisation'
  AND s.capacite_lits > 0
GROUP BY s.id_structure, s.nom_structure, s.type_structure, s.ville,
         s.capacite_lits, DATE_FORMAT(c.date_admission, '%Y-%m'),
         DAY(LAST_DAY(c.date_admission))
ORDER BY annee_mois, taux_occupation_pct DESC;


-- ── 2. Durée Moyenne de Séjour (DMS) par pathologie ──────────────────────────
SELECT
    m.nom_maladie,
    m.categorie,
    m.duree_moyenne_sejour_jours       AS dms_reference_oms,
    COUNT(c.id_consultation)           AS nb_sejours,
    ROUND(AVG(c.duree_sejour_jours), 1) AS dms_observee,
    ROUND(MIN(c.duree_sejour_jours), 0) AS dms_min,
    ROUND(MAX(c.duree_sejour_jours), 0) AS dms_max,
    ROUND(AVG(c.duree_sejour_jours) - m.duree_moyenne_sejour_jours, 1) AS ecart_vs_oms_jours
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE c.date_sortie IS NOT NULL
  AND c.type_consultation = 'Hospitalisation'
GROUP BY m.code_maladie, m.nom_maladie, m.categorie, m.duree_moyenne_sejour_jours
ORDER BY ecart_vs_oms_jours DESC;


-- ── 3. Rotation des lits par structure (indicateur d'efficience) ──────────────
-- Rotation = Admissions / Capacité lits — sur 1 an
SELECT
    s.nom_structure,
    s.ville,
    s.capacite_lits,
    COUNT(c.id_consultation)              AS admissions_annee,
    ROUND(COUNT(c.id_consultation) / s.capacite_lits, 1) AS rotation_lits
FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
WHERE c.type_consultation = 'Hospitalisation'
  AND YEAR(c.date_admission) = 2025
  AND s.capacite_lits > 0
GROUP BY s.id_structure, s.nom_structure, s.ville, s.capacite_lits
ORDER BY rotation_lits DESC;


-- ── 4. Occupation par type de structure (agrégé) ─────────────────────────────
SELECT
    s.type_structure,
    COUNT(DISTINCT s.id_structure)         AS nb_structures,
    SUM(s.capacite_lits)                   AS total_lits,
    COUNT(c.id_consultation)               AS total_hospitalisations_2025,
    ROUND(AVG(c.duree_sejour_jours), 1)    AS dms_moy_jours
FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
WHERE c.type_consultation = 'Hospitalisation'
  AND YEAR(c.date_admission) = 2025
GROUP BY s.type_structure
ORDER BY total_hospitalisations_2025 DESC;


-- ── 5. Prévision simplifiée d'occupation (moving average 3 mois) ──────────────
-- Sert de base aux alertes de capacité prévisionnelles
WITH occupation_mensuelle AS (
    SELECT
        s.id_structure,
        s.nom_structure,
        s.capacite_lits,
        DATE_FORMAT(c.date_admission, '%Y-%m-01') AS date_mois,
        COUNT(*)                                   AS admissions
    FROM consultations c
    JOIN structures_sante s ON c.id_structure = s.id_structure
    WHERE c.type_consultation = 'Hospitalisation'
    GROUP BY s.id_structure, s.nom_structure, s.capacite_lits,
             DATE_FORMAT(c.date_admission, '%Y-%m-01')
)
SELECT
    o1.nom_structure,
    o1.date_mois,
    o1.admissions,
    ROUND(
        (o1.admissions
         + COALESCE(o2.admissions, o1.admissions)
         + COALESCE(o3.admissions, o1.admissions)
        ) / 3, 0
    ) AS moyenne_mobile_3mois
FROM occupation_mensuelle o1
LEFT JOIN occupation_mensuelle o2
    ON o1.id_structure = o2.id_structure
   AND o2.date_mois = DATE_FORMAT(DATE_SUB(o1.date_mois, INTERVAL 1 MONTH), '%Y-%m-01')
LEFT JOIN occupation_mensuelle o3
    ON o1.id_structure = o3.id_structure
   AND o3.date_mois = DATE_FORMAT(DATE_SUB(o1.date_mois, INTERVAL 2 MONTH), '%Y-%m-01')
ORDER BY o1.nom_structure, o1.date_mois;
