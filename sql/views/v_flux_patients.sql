-- =============================================================================
-- v_flux_patients.sql
-- Vue analytique : flux patients (admissions, sorties, occupation journalière)
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

CREATE OR REPLACE VIEW v_flux_patients AS
SELECT
    -- Identifiants
    c.id_consultation,
    c.id_patient,
    c.id_structure,
    s.nom_structure,
    s.type_structure,
    s.ville,
    s.region,
    s.capacite_lits,

    -- Informations patient
    p.sexe,
    TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) AS age_admission,
    CASE
        WHEN TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) < 5  THEN 'Moins de 5 ans'
        WHEN TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) < 15 THEN '5-14 ans'
        WHEN TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) < 30 THEN '15-29 ans'
        WHEN TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) < 60 THEN '30-59 ans'
        ELSE '60 ans et plus'
    END AS tranche_age,
    p.ville_residence,
    p.assurance,

    -- Pathologie
    c.code_maladie,
    m.nom_maladie,
    m.categorie AS categorie_maladie,
    m.declaration_obligatoire,

    -- Dates et durées
    c.date_admission,
    YEAR(c.date_admission)   AS annee_admission,
    MONTH(c.date_admission)  AS mois_admission,
    QUARTER(c.date_admission) AS trimestre_admission,
    DAYOFWEEK(c.date_admission) AS jour_semaine_admission,
    DATE_FORMAT(c.date_admission, '%Y-%m') AS annee_mois,
    c.date_sortie,
    c.duree_sejour_jours,
    COALESCE(c.duree_sejour_jours, DATEDIFF(CURDATE(), c.date_admission)) AS duree_sejour_estimee,

    -- Type et mode
    c.mode_admission,
    c.type_consultation,
    c.issue,

    -- Indicateurs dérivés
    CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END      AS flag_deces,
    CASE WHEN c.issue = 'En cours' THEN 1 ELSE 0 END   AS flag_en_cours,
    CASE WHEN c.date_sortie IS NULL THEN 1 ELSE 0 END  AS flag_hospitalise_actuel,
    CASE WHEN c.mode_admission = 'Urgence' THEN 1 ELSE 0 END AS flag_urgence,

    -- Personnel
    c.id_medecin,
    CONCAT(per.prenom, ' ', per.nom) AS nom_medecin,
    per.role AS role_medecin,

    -- Finance
    c.cout_fcfa

FROM consultations c
JOIN structures_sante   s   ON c.id_structure = s.id_structure
JOIN patients           p   ON c.id_patient   = p.id_patient
JOIN maladies           m   ON c.code_maladie = m.code_maladie
LEFT JOIN personnel_medical per ON c.id_medecin = per.id_personnel;

-- =============================================================================
-- Exemples d'utilisation
-- =============================================================================
-- Admissions du mois courant par structure :
--   SELECT nom_structure, COUNT(*) AS admissions
--   FROM v_flux_patients
--   WHERE annee_mois = DATE_FORMAT(CURDATE(), '%Y-%m')
--   GROUP BY nom_structure ORDER BY admissions DESC;
--
-- Taux de mortalité global :
--   SELECT SUM(flag_deces) / COUNT(*) * 100 AS taux_mortalite_pct
--   FROM v_flux_patients;
