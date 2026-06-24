-- =============================================================================
-- v_indicateurs_epidemio.sql
-- Vue analytique : indicateurs épidémiologiques agrégés par mois / pathologie / zone
-- Calculs conformes aux méthodes OMS (incidence, létalité, couverture)
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

CREATE OR REPLACE VIEW v_indicateurs_epidemio AS
WITH base_mensuelle AS (
    -- Agrégation mensuelle par structure et pathologie
    SELECT
        DATE_FORMAT(c.date_admission, '%Y-%m-01')  AS date_mois,
        YEAR(c.date_admission)                      AS annee,
        MONTH(c.date_admission)                     AS mois,
        QUARTER(c.date_admission)                   AS trimestre,
        c.id_structure,
        s.nom_structure,
        s.type_structure,
        s.ville,
        s.region,
        s.capacite_lits,
        c.code_maladie,
        m.nom_maladie,
        m.categorie             AS categorie_maladie,
        m.declaration_obligatoire,
        m.seuil_alerte_hebdo,
        m.taux_letalite_ref_pct AS taux_letalite_reference,
        m.duree_moyenne_sejour_jours AS dms_reference,

        -- Comptages bruts
        COUNT(*)                                                    AS total_cas,
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)        AS total_deces,
        SUM(CASE WHEN c.issue = 'Guérison' THEN 1 ELSE 0 END)     AS total_guerisons,
        SUM(CASE WHEN c.issue = 'Transfert' THEN 1 ELSE 0 END)    AS total_transferts,
        SUM(CASE WHEN c.mode_admission = 'Urgence' THEN 1 ELSE 0 END) AS cas_urgence,
        SUM(CASE WHEN c.type_consultation = 'Hospitalisation' THEN 1 ELSE 0 END) AS hospitalisations,
        AVG(c.duree_sejour_jours)                                  AS dms_observee,
        AVG(c.cout_fcfa)                                           AS cout_moyen_fcfa,

        -- Tranche d'âge pédiatrique (moins de 5 ans — indicateur OMS clé)
        SUM(CASE
            WHEN TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) < 5 THEN 1
            ELSE 0
        END) AS cas_moins_5ans

    FROM consultations c
    JOIN structures_sante   s ON c.id_structure = s.id_structure
    JOIN maladies           m ON c.code_maladie = m.code_maladie
    JOIN patients           p ON c.id_patient   = p.id_patient
    GROUP BY
        DATE_FORMAT(c.date_admission, '%Y-%m-01'),
        YEAR(c.date_admission),
        MONTH(c.date_admission),
        QUARTER(c.date_admission),
        c.id_structure,
        s.nom_structure, s.type_structure, s.ville, s.region, s.capacite_lits,
        c.code_maladie, m.nom_maladie, m.categorie,
        m.declaration_obligatoire, m.seuil_alerte_hebdo,
        m.taux_letalite_ref_pct, m.duree_moyenne_sejour_jours
)
SELECT
    b.*,

    -- ── Indicateurs de létalité ──
    -- Taux de létalité observé (%)
    ROUND(
        CASE WHEN total_cas > 0 THEN total_deces / total_cas * 100 ELSE 0 END,
        2
    ) AS taux_letalite_observe_pct,

    -- Écart par rapport au taux de référence OMS (points de %)
    ROUND(
        CASE WHEN total_cas > 0
             THEN (total_deces / total_cas * 100) - taux_letalite_reference
             ELSE 0
        END,
        2
    ) AS ecart_letalite_vs_reference,

    -- ── Taux d'urgence ──
    ROUND(
        CASE WHEN total_cas > 0 THEN cas_urgence / total_cas * 100 ELSE 0 END,
        1
    ) AS taux_urgences_pct,

    -- ── DMS comparée ──
    ROUND(dms_observee - dms_reference, 1) AS ecart_dms_jours,

    -- ── Indicateur pédiatrique ──
    ROUND(
        CASE WHEN total_cas > 0 THEN cas_moins_5ans / total_cas * 100 ELSE 0 END,
        1
    ) AS pct_cas_moins_5ans,

    -- ── Alerte épidémique ──
    -- (approximation hebdomadaire : cas mensuels / 4)
    CASE
        WHEN (total_cas / 4) >= seuil_alerte_hebdo THEN 'ALERTE'
        WHEN (total_cas / 4) >= seuil_alerte_hebdo * 0.75 THEN 'VIGILANCE'
        ELSE 'Normal'
    END AS niveau_alerte,

    -- ── Taux de guérison ──
    ROUND(
        CASE WHEN total_cas > 0 THEN total_guerisons / total_cas * 100 ELSE 0 END,
        1
    ) AS taux_guerison_pct

FROM base_mensuelle b;

-- =============================================================================
-- Exemples d'utilisation
-- =============================================================================
-- Top 5 pathologies létales en 2025 :
--   SELECT nom_maladie, SUM(total_deces) AS deces, AVG(taux_letalite_observe_pct) AS letalite
--   FROM v_indicateurs_epidemio
--   WHERE annee = 2025
--   GROUP BY nom_maladie ORDER BY letalite DESC LIMIT 5;
--
-- Alertes actives par région :
--   SELECT region, nom_maladie, SUM(total_cas) AS cas
--   FROM v_indicateurs_epidemio
--   WHERE niveau_alerte = 'ALERTE'
--   GROUP BY region, nom_maladie ORDER BY cas DESC;
