-- =============================================================================
-- v_performance_structures.sql
-- Vue analytique : performance opérationnelle des structures sanitaires
-- KPIs : taux d'occupation, ratio personnel/patients, DMS, flux mensuel
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

CREATE OR REPLACE VIEW v_performance_structures AS
WITH flux_mensuel AS (
    -- Calcul du flux mensuel par structure
    SELECT
        id_structure,
        DATE_FORMAT(date_admission, '%Y-%m-01') AS date_mois,
        YEAR(date_admission)    AS annee,
        MONTH(date_admission)   AS mois,
        COUNT(*)                                                            AS total_admissions,
        SUM(CASE WHEN date_sortie IS NOT NULL THEN 1 ELSE 0 END)          AS total_sorties,
        SUM(CASE WHEN date_sortie IS NULL THEN 1 ELSE 0 END)              AS en_cours,
        SUM(CASE WHEN issue = 'Décès' THEN 1 ELSE 0 END)                  AS deces,
        SUM(CASE WHEN type_consultation = 'Hospitalisation' THEN 1 ELSE 0 END) AS hospitalisations,
        SUM(CASE WHEN mode_admission = 'Urgence' THEN 1 ELSE 0 END)       AS urgences,
        AVG(duree_sejour_jours)                                            AS dms_mois,
        SUM(cout_fcfa)                                                     AS recettes_fcfa,
        -- Journées d'hospitalisation dans le mois (approximation)
        SUM(LEAST(
            COALESCE(duree_sejour_jours, DATEDIFF(CURDATE(), date_admission)),
            DAY(LAST_DAY(date_admission))
        ))                                                                 AS journees_hosp_mois
    FROM consultations
    GROUP BY id_structure, DATE_FORMAT(date_admission, '%Y-%m-01'),
             YEAR(date_admission), MONTH(date_admission)
),
personnel_par_structure AS (
    -- Comptage du personnel actif par structure
    SELECT
        id_structure,
        COUNT(*)                                                          AS total_personnel,
        SUM(CASE WHEN statut = 'Actif' THEN 1 ELSE 0 END)               AS personnel_actif,
        SUM(CASE WHEN role LIKE '%Médecin%' OR role LIKE '%Pédiatre%'
                   OR role LIKE '%Gynécologue%' OR role LIKE '%Chirurgien%'
                   OR role LIKE '%Cardiologue%' THEN 1 ELSE 0 END)       AS nb_medecins,
        SUM(CASE WHEN role LIKE '%Infirmier%' THEN 1 ELSE 0 END)         AS nb_infirmiers
    FROM personnel_medical
    GROUP BY id_structure
)
SELECT
    s.id_structure,
    s.nom_structure,
    s.type_structure,
    s.ville,
    s.region,
    s.capacite_lits,
    s.service_urgences,

    -- Mois de référence
    fm.date_mois,
    fm.annee,
    fm.mois,

    -- Flux
    fm.total_admissions,
    fm.total_sorties,
    fm.en_cours,
    fm.deces,
    fm.hospitalisations,
    fm.urgences,
    ROUND(fm.dms_mois, 1)                 AS dms_observee_jours,
    fm.recettes_fcfa,

    -- ── Taux d'occupation des lits ──
    -- Formule : (journées hosp) / (capacité lits × jours du mois) × 100
    ROUND(
        CASE
            WHEN s.capacite_lits > 0
            THEN fm.journees_hosp_mois
                 / (s.capacite_lits * DAY(LAST_DAY(fm.date_mois)))
                 * 100
            ELSE 0
        END,
        1
    ) AS taux_occupation_lits_pct,

    -- ── Taux de mortalité mensuel ──
    ROUND(
        CASE WHEN fm.total_admissions > 0
             THEN fm.deces / fm.total_admissions * 100
             ELSE 0
        END, 2
    ) AS taux_mortalite_pct,

    -- ── Ratio personnel ──
    COALESCE(pp.total_personnel, 0)        AS total_personnel,
    COALESCE(pp.personnel_actif, 0)        AS personnel_actif,
    COALESCE(pp.nb_medecins, 0)            AS nb_medecins,
    COALESCE(pp.nb_infirmiers, 0)          AS nb_infirmiers,

    -- Ratio patients / médecin dans le mois
    ROUND(
        CASE
            WHEN COALESCE(pp.nb_medecins, 0) > 0
            THEN fm.total_admissions / pp.nb_medecins
            ELSE NULL
        END, 0
    ) AS ratio_patients_par_medecin,

    -- ── Niveau de performance ──
    CASE
        WHEN ROUND(fm.journees_hosp_mois /
                   NULLIF(s.capacite_lits * DAY(LAST_DAY(fm.date_mois)), 0) * 100, 1) > 100
             THEN 'Surchargé'
        WHEN ROUND(fm.journees_hosp_mois /
                   NULLIF(s.capacite_lits * DAY(LAST_DAY(fm.date_mois)), 0) * 100, 1) >= 80
             THEN 'Optimal'
        WHEN ROUND(fm.journees_hosp_mois /
                   NULLIF(s.capacite_lits * DAY(LAST_DAY(fm.date_mois)), 0) * 100, 1) >= 50
             THEN 'Sous-utilisé'
        ELSE 'Faible activité'
    END AS niveau_occupation

FROM flux_mensuel fm
JOIN structures_sante       s  ON fm.id_structure = s.id_structure
LEFT JOIN personnel_par_structure pp ON pp.id_structure = s.id_structure;

-- =============================================================================
-- Exemples d'utilisation
-- =============================================================================
-- Structures surchargées en 2025 :
--   SELECT nom_structure, annee, mois, taux_occupation_lits_pct
--   FROM v_performance_structures
--   WHERE niveau_occupation = 'Surchargé' AND annee = 2025
--   ORDER BY taux_occupation_lits_pct DESC;
--
-- Classement structures par recettes 2025 :
--   SELECT nom_structure, SUM(recettes_fcfa) AS recettes_total
--   FROM v_performance_structures
--   WHERE annee = 2025 GROUP BY nom_structure ORDER BY recettes_total DESC;
